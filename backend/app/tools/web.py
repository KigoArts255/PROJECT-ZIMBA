"""Internet tools: web search and fetching a public web page as plain text.

Fetched pages are untrusted data. Local/private network addresses are refused so a web
request cannot be used to probe services on the user's own machine or network.
"""
from __future__ import annotations

import html as html_lib
import ipaddress
import re
import socket
import urllib.parse
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

import httpx
from pydantic import Field

from app.security.permissions import PermissionLevel
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 Zimba/1.0"
)
SEARCH_URL = "https://lite.duckduckgo.com/lite/"
MAX_PAGE_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 4
TEXT_TYPES = {
    "text/html", "text/plain", "text/markdown", "application/xhtml+xml",
    "application/json", "application/xml", "text/xml",
}
SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "head", "iframe", "object"}
BLOCK_TAGS = {
    "p", "div", "section", "article", "header", "footer", "main", "aside", "nav",
    "li", "ul", "ol", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6", "br", "hr",
    "blockquote", "pre", "figure", "figcaption", "form",
}


class WebSearchArgs(StrictModel):
    query: str = Field(min_length=1, max_length=200)
    max_results: int = Field(default=5, ge=1, le=10)


class WebFetchArgs(StrictModel):
    url: str = Field(min_length=1, max_length=2048)
    max_chars: int = Field(default=4000, ge=200, le=12000)


# --- testable network helpers -------------------------------------------------
def _resolve_host(host: str) -> List[str]:
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError(f"I couldn't find the website '{host}'.") from exc
    addresses = []
    for info in infos:
        address = str(info[4][0]).split("%", 1)[0]
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise ValueError(f"I couldn't find the website '{host}'.")
    return addresses


def _validate_url(url: str) -> str:
    raw = str(url or "").strip()
    if not raw or len(raw) > 2048 or any(ord(ch) < 32 for ch in raw):
        raise ValueError("That web address is not valid.")
    parts = urllib.parse.urlsplit(raw)
    if parts.scheme not in ("http", "https"):
        raise ValueError("I only use http and https web addresses.")
    if parts.username or parts.password:
        raise ValueError("Web addresses containing login details are not allowed.")
    host = parts.hostname
    if not host:
        raise ValueError("That web address has no host name.")
    for address in _resolve_host(host):
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as exc:
            raise ValueError("That web address could not be checked.") from exc
        if not ip.is_global:
            raise ValueError("I won't fetch local or private network addresses.")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))


def _get(url: str, timeout: float = 20.0) -> httpx.Response:
    return httpx.get(
        url,
        timeout=timeout,
        follow_redirects=False,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5"},
    )


# --- HTML parsing -------------------------------------------------------------
class _SearchParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: List[Tuple[str, str]] = []
        self.snippets: List[str] = []
        self._href: Optional[str] = None
        self._link_parts: List[str] = []
        self._snippet_parts: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attributes = {name.lower(): (value or "") for name, value in attrs}
        if tag == "a" and "result-link" in attributes.get("class", "").split():
            self._href = attributes.get("href", "")
            self._link_parts = []
        elif tag == "td" and "result-snippet" in attributes.get("class", "").split():
            self._snippet_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            text = " ".join("".join(self._link_parts).split())
            if text:
                self.links.append((self._href, text))
            self._href = None
            self._link_parts = []
        elif tag == "td" and self._snippet_parts is not None:
            self.snippets.append(" ".join("".join(self._snippet_parts).split()))
            self._snippet_parts = None

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._link_parts.append(data)
        if self._snippet_parts is not None:
            self._snippet_parts.append(data)


def _decode_result_url(href: str) -> str:
    if href.startswith("//"):
        href = "https:" + href
    parts = urllib.parse.urlsplit(href)
    host = (parts.hostname or "").lower()
    if host.endswith("duckduckgo.com") and parts.path.startswith("/l/"):
        query = urllib.parse.parse_qs(parts.query)
        if query.get("uddg"):
            return query["uddg"][0]
    return href


def _parse_search_results(html: str, max_results: int) -> List[Dict[str, str]]:
    parser = _SearchParser()
    try:
        parser.feed(html)
    except Exception:
        return []
    results: List[Dict[str, str]] = []
    for index, (href, title) in enumerate(parser.links):
        url = _decode_result_url(href)
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            continue
        snippet = parser.snippets[index] if index < len(parser.snippets) else ""
        results.append({"title": title, "url": url, "snippet": snippet})
        if len(results) >= max_results:
            break
    return results


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: List[str] = []
        self.title_parts: List[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag == "title":
            self._in_title = True
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag.lower() in ("br", "hr"):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS:
            if self._skip_depth:
                self._skip_depth -= 1
            return
        if tag == "title":
            self._in_title = False
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
            return
        if self._skip_depth:
            return
        self.parts.append(data)


def html_to_text(html: str) -> Tuple[str, str]:
    parser = _TextParser()
    try:
        parser.feed(html)
    except Exception:
        return " ".join(html.split()), ""
    text = html_lib.unescape("".join(parser.parts)).replace("\r", "")
    lines = []
    for raw_line in text.split("\n"):
        line = re.sub(r"[ \t\f\v]+", " ", raw_line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines), " ".join("".join(parser.title_parts).split())


# --- handlers -----------------------------------------------------------------
def web_search(args: WebSearchArgs, _ctx: ToolContext) -> ToolResult:
    url = SEARCH_URL + "?" + urllib.parse.urlencode({"q": args.query})
    try:
        checked = _validate_url(url)
        response = _get(checked, timeout=20.0)
        if response.status_code >= 400:
            return ToolResult(False, f"The web search service returned HTTP {response.status_code}.")
        results = _parse_search_results(response.text, args.max_results)
    except ValueError as exc:
        return ToolResult(False, str(exc))
    except httpx.HTTPError as exc:
        return ToolResult(False, f"I couldn't reach the web search service ({exc.__class__.__name__}). Check the internet connection.")
    if not results:
        return ToolResult(True, f"No web results found for '{args.query}'.", {"query": args.query, "results": []})
    lines = [f"Web results for '{args.query}':"]
    for index, item in enumerate(results, 1):
        lines.append(f"{index}. {item['title']}\n   {item['url']}")
        if item["snippet"]:
            lines.append(f"   {item['snippet']}")
    return ToolResult(True, "\n".join(lines), {"query": args.query, "results": results})


def web_fetch(args: WebFetchArgs, _ctx: ToolContext) -> ToolResult:
    current = args.url
    response = None
    try:
        for _ in range(MAX_REDIRECTS + 1):
            checked = _validate_url(current)
            response = _get(checked, timeout=20.0)
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    return ToolResult(False, "The web page redirected without a destination.")
                current = urllib.parse.urljoin(checked, location)
                continue
            break
        else:
            return ToolResult(False, "That web page redirected too many times.")
    except ValueError as exc:
        return ToolResult(False, str(exc))
    except httpx.HTTPError as exc:
        return ToolResult(False, f"I couldn't reach that web page ({exc.__class__.__name__}). Check the internet connection.")
    if response is None:
        return ToolResult(False, "I couldn't fetch that web page.")
    if response.status_code >= 400:
        return ToolResult(False, f"The web page returned HTTP {response.status_code}.")
    content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type and content_type not in TEXT_TYPES and not content_type.startswith("text/"):
        return ToolResult(False, f"That link is not a text page ({content_type or 'unknown type'}).")
    try:
        body = response.content
    except Exception:
        body = b""
    if len(body) > MAX_PAGE_BYTES:
        return ToolResult(False, "That web page is too large to read safely (over 2 MB).")
    raw = response.text or ""
    if content_type in ("text/html", "application/xhtml+xml"):
        text, title = html_to_text(raw)
    else:
        text, title = " ".join(raw.split()), ""
    truncated = len(text) > args.max_chars
    text = text[: args.max_chars]
    heading = f"{title}\n" if title else ""
    suffix = "\n[truncated]" if truncated else ""
    message = f"{heading}{text}{suffix}".strip() or "That page had no readable text."
    return ToolResult(
        True, message,
        {"url": current, "title": title, "truncated": truncated, "characters": len(text)},
    )


def build_web_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("web_search", "Search the internet and return result titles, links and snippets.", L.LOW, WebSearchArgs, web_search),
        Tool("web_fetch", "Fetch a public web page and return its readable text.", L.LOW, WebFetchArgs, web_fetch),
    ]
    return {t.name: t for t in tools}
