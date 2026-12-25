import httpx
import pytest

from app.tools import web

SEARCH_HTML = """
<html><body><table>
<tr><td><a rel="nofollow" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fa&amp;rut=1" class="result-link">Example A</a></td></tr>
<tr><td class="result-snippet">First <b>snippet</b> here.</td></tr>
<tr><td><a href="https://example.org/b" class="result-link">Example B</a></td></tr>
<tr><td class="result-snippet">Second snippet.</td></tr>
<tr><td><a href="javascript:alert(1)" class="result-link">Bad link</a></td></tr>
</table></body></html>
"""

PAGE_HTML = """
<html><head><title>Test Page</title><style>body{color:red}</style></head>
<body><script>alert("x")</script><h1>Heading</h1><p>First paragraph.</p>
<p>Second &amp; last paragraph.</p></body></html>
"""


def reply(url, status=200, text="", headers=None):
    return httpx.Response(status, text=text, headers=headers or {}, request=httpx.Request("GET", url))


def public_dns(monkeypatch):
    monkeypatch.setattr(web, "_resolve_host", lambda host: ["93.184.216.34"])


# --- result parsing ---------------------------------------------------------
def test_search_parser_decodes_links_and_skips_bad_schemes():
    results = web._parse_search_results(SEARCH_HTML, 5)
    assert [r["url"] for r in results] == ["https://example.com/a", "https://example.org/b"]
    assert results[0]["title"] == "Example A" and results[0]["snippet"] == "First snippet here."
    assert results[1]["snippet"] == "Second snippet."
    assert len(web._parse_search_results(SEARCH_HTML, 1)) == 1


def test_search_parser_handles_garbage_without_crashing():
    assert web._parse_search_results("<a class='result-link'", 3) == []


# --- URL validation ---------------------------------------------------------
@pytest.mark.parametrize("url", [
    "file:///C:/Windows/System32/config/SAM",
    "ftp://example.com/file",
    "javascript:alert(1)",
    "https://user:pass@example.com/",
    "https://example.com/\x00bad",
    "not a url",
])
def test_validate_url_rejects_unsafe_addresses(url):
    with pytest.raises(ValueError):
        web._validate_url(url)


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.5", "192.168.1.20", "169.254.169.254", "::1", "fc00::1"])
def test_validate_url_blocks_local_and_private_addresses(monkeypatch, address):
    monkeypatch.setattr(web, "_resolve_host", lambda host: [address])
    with pytest.raises(ValueError, match="local or private"):
        web._validate_url("http://internal.example/status")


def test_validate_url_allows_public_address(monkeypatch):
    public_dns(monkeypatch)
    assert web._validate_url("https://example.com") == "https://example.com/"
    assert web._validate_url("https://example.com/page?q=1#frag") == "https://example.com/page?q=1"


def test_validate_url_reports_unknown_host(monkeypatch):
    def fail(_host):
        raise ValueError("I couldn't find the website 'missing.example'.")

    monkeypatch.setattr(web, "_resolve_host", fail)
    with pytest.raises(ValueError, match="couldn't find"):
        web._validate_url("https://missing.example/")


# --- handlers ---------------------------------------------------------------
def test_web_search_returns_results(manager, monkeypatch):
    public_dns(monkeypatch)
    seen = {}

    def fake_get(url, timeout=20.0):
        seen["url"] = url
        return reply(url, text=SEARCH_HTML)

    monkeypatch.setattr(web, "_get", fake_get)
    out = manager.execute("web_search", {"query": "python docs", "max_results": 2})
    assert out.status == "ok" and out.level == 1
    assert len(out.data["results"]) == 2
    assert "python+docs" in seen["url"] and seen["url"].startswith(web.SEARCH_URL)


def test_web_search_handles_http_and_network_errors(manager, monkeypatch):
    public_dns(monkeypatch)
    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: reply(url, status=503))
    assert manager.execute("web_search", {"query": "x"}).status == "failed"

    def boom(url, timeout=20.0):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(web, "_get", boom)
    out = manager.execute("web_search", {"query": "x"})
    assert out.status == "failed" and "internet connection" in out.message


def test_web_search_with_no_results_is_still_ok(manager, monkeypatch):
    public_dns(monkeypatch)
    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: reply(url, text="<html></html>"))
    out = manager.execute("web_search", {"query": "zzzz"})
    assert out.status == "ok" and out.data["results"] == []


def test_html_to_text_drops_scripts_and_styles():
    text, title = web.html_to_text(PAGE_HTML)
    assert title == "Test Page"
    assert "Heading" in text and "First paragraph." in text and "Second & last paragraph." in text
    assert "alert" not in text and "color:red" not in text


def test_web_fetch_returns_page_text(manager, monkeypatch):
    public_dns(monkeypatch)
    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: reply(url, text=PAGE_HTML, headers={"content-type": "text/html; charset=utf-8"}))
    out = manager.execute("web_fetch", {"url": "https://example.com/news", "max_chars": 1000})
    assert out.status == "ok" and out.data["title"] == "Test Page"
    assert "First paragraph." in out.message and out.data["truncated"] is False


def test_web_fetch_follows_redirect_but_validates_each_hop(manager, monkeypatch):
    def public(host):
        return ["93.184.216.34"]

    monkeypatch.setattr(web, "_resolve_host", public)
    calls = []

    def redirecting(url, timeout=20.0):
        calls.append(url)
        if len(calls) == 1:
            return reply(url, status=302, headers={"location": "/final"})
        return reply(url, text="plain body", headers={"content-type": "text/plain"})

    monkeypatch.setattr(web, "_get", redirecting)
    out = manager.execute("web_fetch", {"url": "https://example.com/start"})
    assert out.status == "ok" and out.data["url"] == "https://example.com/final"
    assert calls == ["https://example.com/start", "https://example.com/final"]

    # A redirect that points at a private address must be refused before fetching it.
    monkeypatch.setattr(web, "_resolve_host", lambda host: ["93.184.216.34"] if host == "example.com" else ["10.0.0.8"])
    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: reply(url, status=302, headers={"location": "http://intranet.local/secret"}))
    blocked = manager.execute("web_fetch", {"url": "https://example.com/"})
    assert blocked.status == "failed" and "local or private" in blocked.message


def test_web_fetch_limits_types_size_and_length(manager, monkeypatch):
    public_dns(monkeypatch)
    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: httpx.Response(
        200, content=b"\x89PNG", headers={"content-type": "image/png"}, request=httpx.Request("GET", url)))
    assert manager.execute("web_fetch", {"url": "https://example.com/a.png"}).status == "failed"

    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: httpx.Response(
        200, content=b"x" * (web.MAX_PAGE_BYTES + 1), headers={"content-type": "text/plain"}, request=httpx.Request("GET", url)))
    big = manager.execute("web_fetch", {"url": "https://example.com/big.txt"})
    assert big.status == "failed" and "2 MB" in big.message

    monkeypatch.setattr(web, "_get", lambda url, timeout=20.0: reply(url, text="word " * 500, headers={"content-type": "text/plain"}))
    cut = manager.execute("web_fetch", {"url": "https://example.com/", "max_chars": 200})
    assert cut.status == "ok" and cut.data["truncated"] is True and "[truncated]" in cut.message
