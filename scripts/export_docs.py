#!/usr/bin/env python
"""Export the ZIMBA markdown documents as downloadable Word (.docx) and PDF files.

Usage (from the project root, any Python that has the project's docs on disk works):

    .venv\\Scripts\\python.exe scripts\\export_docs.py            # export everything
    python scripts\\export_docs.py --only ZIMBA_SRS --formats pdf
    python scripts\\export_docs.py --formats docx

* DOCX is generated with the Python standard library only (no extra packages).
* PDF uses PyMuPDF (``pip install pymupdf``) when it is available. If PyMuPDF is
  missing the DOCX files are still written and the PDF step is skipped with a note.

Outputs are written next to the source markdown in ``docs/``:

    docs/ZIMBA_SRS.docx / docs/ZIMBA_SRS.pdf
    docs/CHANGES.docx   / docs/CHANGES.pdf
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import os
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

PROJECT_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_DIR / "docs"

# The documents offered for download by the ZIMBA page and this exporter.
DOCUMENTS: Dict[str, Dict[str, str]] = {
    "ZIMBA_SRS": {
        "title": "ZIMBA System Requirement Specifications",
        "footer": "ZIMBA — System Requirement Specifications (ZIMBA/SRS/001)",
    },
    "CHANGES": {
        "title": "ZIMBA Reinvention — Change Log",
        "footer": "ZIMBA — Reinvention Change Log",
    },
}

FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
BODY_FONT_FILES = {"regular": "segoeui.ttf", "bold": "segoeuib.ttf", "italic": "segoeuii.ttf", "mono": "consola.ttf"}


# ===========================================================================================
# Markdown -> blocks (shared by the Word and PDF writers)
# ===========================================================================================
@dataclass
class Block:
    kind: str                       # heading | para | list | table | code | quote | hr
    text: str = ""
    level: int = 0
    items: List[Tuple[int, str, str]] = field(default_factory=list)   # (depth, marker, text)
    header: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    lang: str = ""


def _split_cells(line: str) -> List[str]:
    """Split a markdown table row on unescaped pipes."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells: List[str] = []
    buf: List[str] = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def _is_table_separator(line: str) -> bool:
    if not line.strip().startswith("|"):
        return False
    cells = _split_cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", cell.replace(" ", "")) for cell in cells)


def _is_block_start(line: str) -> bool:
    stripped = line.lstrip()
    return (
        not stripped
        or stripped.startswith("```")
        or stripped.startswith("|")
        or stripped.startswith(">")
        or re.match(r"^#{1,6}\s", stripped) is not None
        or re.match(r"^([-*+]|\d+[.)])\s+", stripped) is not None
        or re.match(r"^(?:---+|\*\*\*+|___+)\s*$", stripped) is not None
    )


LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def parse_markdown(text: str) -> List[Block]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    blocks: List[Block] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            code_lines: List[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            blocks.append(Block("code", text="\n".join(code_lines), lang=lang))
            continue

        # Heading
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            blocks.append(Block("heading", text=m.group(2).strip(), level=len(m.group(1))))
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^(?:---+|\*\*\*+|___+)\s*$", stripped):
            blocks.append(Block("hr"))
            i += 1
            continue

        # Table
        if stripped.startswith("|"):
            table_lines: List[str] = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            has_sep = len(table_lines) >= 2 and _is_table_separator(table_lines[1])
            header = _split_cells(table_lines[0])
            body_lines = table_lines[2:] if has_sep else table_lines[1:]
            rows = [_split_cells(row) for row in body_lines if not _is_table_separator(row)]
            width = max([len(header)] + [len(r) for r in rows])
            header = header + [""] * (width - len(header))
            rows = [r + [""] * (width - len(r)) for r in rows]
            blocks.append(Block("table", header=header, rows=rows))
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append(Block("quote", text=" ".join(q.strip() for q in quote_lines if q.strip())))
            continue

        # List
        m = LIST_RE.match(line)
        if m:
            items: List[Tuple[int, str, str]] = []
            while i < n:
                m = LIST_RE.match(lines[i])
                if m:
                    indent, marker, content = m.groups()
                    depth = max(0, len(indent.expandtabs(2)) // 2)
                    disp = "\u2022" if marker in ("-", "*", "+") else marker
                    items.append((depth, disp, content.strip()))
                    i += 1
                    continue
                if items and lines[i].strip() and lines[i].startswith(("  ", "\t")) and not _is_block_start(lines[i].strip()):
                    depth, disp, content = items[-1]
                    items[-1] = (depth, disp, content + " " + lines[i].strip())
                    i += 1
                    continue
                break
            blocks.append(Block("list", items=items))
            continue

        # Paragraph
        para_lines: List[str] = [stripped]
        i += 1
        while i < n and not _is_block_start(lines[i]):
            para_lines.append(lines[i].strip())
            i += 1
        blocks.append(Block("para", text=" ".join(para_lines)))
    return blocks


# ---- inline formatting ------------------------------------------------------------------------
Run = Tuple[str, bool, bool, bool, Optional[str]]   # text, bold, italic, code, link


def parse_inline(text: str) -> List[Run]:
    """Split a line of markdown into styled runs (bold, italic, code, link)."""
    runs: List[Run] = []
    buf: List[str] = []

    def add(value: str, bold: bool = False, italic: bool = False, code: bool = False,
            link: Optional[str] = None) -> None:
        runs.append((value, bold, italic, code, link))

    def flush() -> None:
        if buf:
            add("".join(buf))
            buf.clear()

    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "`":
            j = text.find("`", i + 1)
            if j != -1:
                flush()
                add(text[i + 1:j], code=True)
                i = j + 1
                continue
        if text.startswith("**", i):
            j = text.find("**", i + 2)
            if j != -1:
                flush()
                for t, b, it, code, link in parse_inline(text[i + 2:j]):
                    add(t, True, it, code, link)
                i = j + 2
                continue
        if ch == "*" and i + 1 < n and text[i + 1] != "*":
            j = text.find("*", i + 1)
            if j != -1 and (j + 1 >= n or text[j + 1] != "*") and text[i + 1:j] != "":
                flush()
                for t, b, it, code, link in parse_inline(text[i + 1:j]):
                    add(t, b, True, code, link)
                i = j + 1
                continue
        if ch == "[":
            close = text.find("](", i + 1)
            if close != -1:
                end = text.find(")", close + 2)
                if end != -1:
                    label = text[i + 1:close]
                    url = text[close + 2:end].strip()
                    if url and not url.startswith("#"):
                        flush()
                        add(label, link=url)
                        i = end + 1
                        continue
        buf.append(ch)
        i += 1
    flush()
    return runs


def plain(text: str) -> str:
    return "".join(r[0] for r in parse_inline(text))


# ===========================================================================================
# DOCX writer
# ===========================================================================================
W_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
)
TWIP_PAGE_WIDTH = 9638  # A4 width minus 2 cm margins on each side
TABLE_BORDER = '<w:top w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/><w:left w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/><w:right w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0D7E2"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="D0D7E2"/>'


def _esc(text: str) -> str:
    return xml_escape(text, {'"': "&quot;"})


def _w(text: str) -> str:
    return f'<w:t xml:space="preserve">{_esc(text)}</w:t>'


class DocxWriter:
    def __init__(self, title: str, footer: str) -> None:
        self.title = title
        self.footer = footer
        self.parts: List[str] = []
        self.links: Dict[str, str] = {}
        self._next_rid = 2  # rId1 is the footer relationship

    # ---- inline runs -------------------------------------------------------------------------
    def _run_xml(self, text: str, bold: bool = False, italic: bool = False, code: bool = False,
                 color: Optional[str] = None, underline: bool = False) -> str:
        props = []
        if code:
            props.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
            props.append('<w:sz w:val="17"/><w:szCs w:val="17"/>')
            props.append('<w:shd w:val="clear" w:color="auto" w:fill="EEF2F7"/>')
        if bold:
            props.append("<w:b/><w:bCs/>")
        if italic:
            props.append("<w:i/><w:iCs/>")
        if color:
            props.append(f'<w:color w:val="{color}"/>')
        if underline:
            props.append('<w:u w:val="single"/>')
        return f"<w:r><w:rPr>{''.join(props)}</w:rPr>{_w(text)}</w:r>"

    def _runs_xml(self, runs: Sequence[Run], size: Optional[int] = None, color: Optional[str] = None,
                  force_bold: bool = False, header: bool = False) -> str:
        out: List[str] = []
        size_open = f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>' if size else ""
        for text, bold, italic, code, link in runs:
            if code:
                out.append(self._run_xml(text, bold=bold or force_bold or header, italic=italic, code=True,
                                         color=color or ("FFFFFF" if header else None)))
                continue
            if link:
                rid = self._link_rid(link)
                inner = self._run_xml(text, bold=bold, italic=italic, color="0563C1", underline=True)
                out.append(f'<w:hyperlink r:id="{rid}" w:history="1">{inner}</w:hyperlink>')
                continue
            run_props = []
            if size_open:
                run_props.append(size_open)
            if bold or force_bold or header:
                run_props.append("<w:b/><w:bCs/>")
            if italic:
                run_props.append("<w:i/><w:iCs/>")
            c = color or ("FFFFFF" if header else None)
            if c:
                run_props.append(f'<w:color w:val="{c}"/>')
            out.append(f"<w:r><w:rPr>{''.join(run_props)}</w:rPr>{_w(text)}</w:r>")
        return "".join(out)

    def _link_rid(self, url: str) -> str:
        if url not in self.links:
            self.links[url] = f"rId{self._next_rid}"
            self._next_rid += 1
        return self.links[url]

    # ---- block writers -----------------------------------------------------------------------
    def add_heading(self, text: str, level: int) -> None:
        style = {1: "Heading1", 2: "Heading2", 3: "Heading3"}.get(level, "Heading4")
        stripped = plain(text)
        self.parts.append(f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{self._run_xml(stripped)}</w:p>')

    def add_paragraph(self, text: str, style: Optional[str] = None, align: Optional[str] = None) -> None:
        runs = parse_inline(text)
        props = f'<w:pStyle w:val="{style}"/>' if style else ""
        if align:
            props += f'<w:jc w:val="{align}"/>'
        self.parts.append(f"<w:p><w:pPr>{props}</w:pPr>{self._runs_xml(runs)}</w:p>")

    def add_quote(self, text: str) -> None:
        runs = parse_inline(text)
        self.parts.append(f'<w:p><w:pPr><w:pStyle w:val="Quote"/></w:pPr>{self._runs_xml(runs)}</w:p>')

    def add_hr(self) -> None:
        self.parts.append('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="9DB4D6"/></w:pBdr></w:pPr></w:p>')

    def add_code(self, text: str) -> None:
        lines = text.split("\n") if text else [""]
        for line in lines:
            self.parts.append(
                '<w:p><w:pPr><w:pStyle w:val="Code"/>'
                '<w:shd w:val="clear" w:color="auto" w:fill="F3F5F8"/>'
                '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                f"{self._run_xml(line or ' ')}</w:p>"
            )
        self.parts.append('<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')

    def add_list(self, items: Sequence[Tuple[int, str, str]]) -> None:
        for depth, marker, content in items:
            left = 360 + depth * 320
            runs = parse_inline(content)
            self.parts.append(
                f'<w:p><w:pPr><w:pStyle w:val="ListPara"/>'
                f'<w:tabs><w:tab w:val="left" w:pos="{left}"/></w:tabs>'
                f'<w:ind w:left="{left}" w:hanging="300"/></w:pPr>'
                f'<w:r><w:rPr><w:b/></w:rPr>{_w(marker)}<w:tab/></w:r>'
                f"{self._runs_xml(runs)}</w:p>"
            )
        self.parts.append('<w:p><w:pPr><w:spacing w:after="40"/></w:pPr></w:p>')

    def add_table(self, header: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
        ncols = max([len(header)] + [len(r) for r in rows]) if header or rows else 0
        if ncols == 0:
            return
        # Column widths follow the longest cell in each column (capped so long
        # prose columns do not squeeze short ones such as dates or versions).
        weights = []
        for col in range(ncols):
            cells = [header[col] if col < len(header) else ""] + [r[col] if col < len(r) else "" for r in rows]
            longest = max(len(plain(c)) for c in cells)
            weights.append(max(6.0, min(48.0, longest) + 6.0))
        total = sum(weights)
        widths = [max(700, int(TWIP_PAGE_WIDTH * w / total)) for w in weights]
        scale = TWIP_PAGE_WIDTH / sum(widths)
        widths = [int(w * scale) for w in widths]
        widths[-1] = TWIP_PAGE_WIDTH - sum(widths[:-1])

        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        out = [
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{TWIP_PAGE_WIDTH}" w:type="dxa"/>'
            f"<w:tblBorders>{TABLE_BORDER}</w:tblBorders>"
            '<w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
            '<w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'
            f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid>"
        ]

        bold_first_col = bool(header) and header[0] in ("Field", "Req Name")

        def cell_xml(text: str, col: int, is_header: bool, shade: Optional[str]) -> str:
            parts = [f'<w:tc><w:tcPr><w:tcW w:w="{widths[col]}" w:type="dxa"/>']
            if shade:
                parts.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>')
            parts.append('</w:tcPr>')
            segments = re.split(r"<br\s*/?>", text, flags=re.IGNORECASE)
            for seg in segments:
                runs = parse_inline(seg.strip())
                force_bold = (not is_header) and bold_first_col and col == 0
                color = "FFFFFF" if is_header else None
                parts.append(
                    f'<w:p><w:pPr><w:pStyle w:val="TableText"/><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                    f"{self._runs_xml(runs, size=18, color=color, force_bold=force_bold, header=is_header)}</w:p>"
                )
            parts.append("</w:tc>")
            return "".join(parts)

        out.append("<w:tr><w:trPr><w:tblHeader/></w:trPr>")
        out.extend(cell_xml(header[c], c, True, "1F4E79") for c in range(ncols))
        out.append("</w:tr>")
        for r_idx, row in enumerate(rows):
            shade = "F5F8FC" if r_idx % 2 == 1 else None
            out.append("<w:tr>")
            out.extend(cell_xml(row[c] if c < len(row) else "", c, False, shade) for c in range(ncols))
            out.append("</w:tr>")
        out.append("</w:tbl>")
        self.parts.append("".join(out))
        self.parts.append('<w:p><w:pPr><w:spacing w:after="80"/></w:pPr></w:p>')

    # ---- package -----------------------------------------------------------------------------
    def _document_xml(self) -> str:
        sect = (
            "<w:sectPr>"
            '<w:footerReference w:type="default" r:id="rId1"/>'
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
            'w:header="720" w:footer="680" w:gutter="0"/>'
            "</w:sectPr>"
        )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f"<w:document {W_NS}><w:body>{''.join(self.parts)}{sect}</w:body></w:document>"
        )

    def _styles_xml(self) -> str:
        def pstyle(style_id: str, name: str, props: str, run_props: str = "", based: str = "Normal", extra: str = "") -> str:
            return (
                f'<w:style w:type="paragraph" w:styleId="{style_id}">'
                f'<w:name w:val="{name}"/><w:basedOn w:val="{based}"/><w:next w:val="Normal"/>{extra}'
                f"<w:pPr>{props}</w:pPr><w:rPr>{run_props}</w:rPr></w:style>"
            )

        styles = [
            pstyle("Normal", "Normal", '<w:spacing w:after="100" w:line="264" w:lineRule="auto"/>',
                   '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="21"/><w:szCs w:val="21"/>'
                   '<w:lang w:val="en-GB"/>', based="Normal", extra="<w:qFormat/>"),
        ]
        # Normal cannot be based on itself; replace that entry.
        styles[0] = (
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/><w:qFormat/>'
            '<w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr>'
            '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
            '<w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-GB"/></w:rPr></w:style>'
        )
        styles += [
            pstyle("Heading1", "heading 1",
                   '<w:keepNext/><w:keepLines/><w:spacing w:before="280" w:after="140"/><w:outlineLvl w:val="0"/>',
                   '<w:b/><w:bCs/><w:color w:val="1F3864"/><w:sz w:val="34"/><w:szCs w:val="34"/>',
                   extra="<w:qFormat/>"),
            pstyle("Heading2", "heading 2",
                   '<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="100"/><w:outlineLvl w:val="1"/>',
                   '<w:b/><w:bCs/><w:color w:val="2E5A8A"/><w:sz w:val="28"/><w:szCs w:val="28"/>',
                   extra="<w:qFormat/>"),
            pstyle("Heading3", "heading 3",
                   '<w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="2"/>',
                   '<w:b/><w:bCs/><w:color w:val="1F4E79"/><w:sz w:val="24"/><w:szCs w:val="24"/>',
                   extra="<w:qFormat/>"),
            pstyle("Heading4", "heading 4",
                   '<w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="60"/><w:outlineLvl w:val="3"/>',
                   '<w:b/><w:bCs/><w:i/><w:iCs/><w:color w:val="2459A6"/><w:sz w:val="22"/><w:szCs w:val="22"/>',
                   extra="<w:qFormat/>"),
            pstyle("Code", "Code",
                   '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                   '<w:ind w:left="120" w:right="120"/><w:jc w:val="left"/>',
                   '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
                   '<w:sz w:val="17"/><w:szCs w:val="17"/><w:color w:val="1F2937"/>'),
            pstyle("Quote", "Quote",
                   '<w:spacing w:before="60" w:after="140"/><w:ind w:left="300" w:right="160"/>'
                   '<w:pBdr><w:left w:val="single" w:sz="12" w:space="8" w:color="4AA8FF"/></w:pBdr>',
                   '<w:i/><w:iCs/><w:color w:val="3B4A63"/>'),
            pstyle("ListPara", "List Paragraph",
                   '<w:spacing w:after="40" w:line="264" w:lineRule="auto"/>', '<w:sz w:val="21"/><w:szCs w:val="21"/>'),
            pstyle("TableText", "Table Text",
                   '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>',
                   '<w:sz w:val="18"/><w:szCs w:val="18"/>'),
        ]
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles {W_NS}><w:docDefaults>'
            '<w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/>'
            '<w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
            f"</w:docDefaults>{''.join(styles)}</w:styles>"
        )

    def _footer_xml(self) -> str:
        def field(code: str) -> str:
            return (
                '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                f'<w:r><w:instrText xml:space="preserve"> {code} </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                "<w:r><w:t>1</w:t></w:r>"
                '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
            )

        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:ftr {W_NS}><w:p><w:pPr><w:jc w:val="center"/>'
            '<w:spacing w:before="0" w:after="0"/></w:pPr>'
            '<w:r><w:rPr><w:color w:val="5A6B85"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
            f"{_w(self.footer + '   |   Page ')}</w:r>"
            f"{field('PAGE')}"
            '<w:r><w:rPr><w:color w:val="5A6B85"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
            f"{_w(' of ')}</w:r>"
            f"{field('NUMPAGES')}"
            "</w:p></w:ftr>"
        )

    def save(self, path: Path) -> None:
        document_xml = self._document_xml()
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        core = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<dc:title>{_esc(self.title)}</dc:title>"
            "<dc:creator>ZIMBA Project Team</dc:creator>"
            "<cp:lastModifiedBy>ZIMBA Project Team</cp:lastModifiedBy>"
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
            "</cp:coreProperties>"
        )
        app = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            f"<Application>ZIMBA export script</Application></Properties>"
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
            "</Types>"
        )
        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
            "</Relationships>"
        )
        doc_rels = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>',
        ]
        for url, rid in self.links.items():
            doc_rels.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
                f'Target="{_esc(url)}" TargetMode="External"/>'
            )
        doc_rels.append("</Relationships>")

        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("word/document.xml", document_xml)
            zf.writestr("word/styles.xml", self._styles_xml())
            zf.writestr("word/footer1.xml", self._footer_xml())
            zf.writestr("word/_rels/document.xml.rels", "".join(doc_rels))
            zf.writestr("docProps/core.xml", core)
            zf.writestr("docProps/app.xml", app)


def write_docx(blocks: Sequence[Block], out_path: Path, title: str, footer: str) -> None:
    doc = DocxWriter(title, footer)
    for block in blocks:
        if block.kind == "heading":
            doc.add_heading(block.text, block.level)
        elif block.kind == "para":
            doc.add_paragraph(block.text)
        elif block.kind == "quote":
            doc.add_quote(block.text)
        elif block.kind == "hr":
            doc.add_hr()
        elif block.kind == "code":
            doc.add_code(block.text)
        elif block.kind == "list":
            doc.add_list(block.items)
        elif block.kind == "table":
            doc.add_table(block.header, block.rows)
    doc.save(out_path)


# ===========================================================================================
# PDF writer (PyMuPDF Story)
# ===========================================================================================
PDF_CSS = """
@font-face {font-family: zbody; src: url(segoeui.ttf);}
@font-face {font-family: zbody; src: url(segoeuib.ttf); font-weight: bold;}
@font-face {font-family: zbody; src: url(segoeuii.ttf); font-style: italic;}
@font-face {font-family: zmono; src: url(consola.ttf);}
* { font-family: zbody; }
body { font-family: zbody; font-size: 9.6pt; line-height: 1.42; color: #1b2434; }
h1 { font-size: 19pt; color: #1F3864; margin: 4pt 0 10pt 0; padding-bottom: 4pt; border-bottom: 1.4pt solid #2459ff; page-break-after: avoid; }
h2 { font-size: 13.5pt; color: #2E5A8A; margin: 16pt 0 6pt 0; page-break-after: avoid; }
h3 { font-size: 11.6pt; color: #1F4E79; margin: 14pt 0 5pt 0; page-break-after: avoid; }
h4 { font-size: 10.4pt; color: #2459A6; margin: 12pt 0 4pt 0; page-break-after: avoid; }
p { margin: 0 0 6pt 0; }
code { font-family: zmono; font-size: 8.4pt; background-color: #EEF2F7; color: #1f2937; }
pre { font-family: zmono; font-size: 8pt; background-color: #F3F5F8; border: 0.6pt solid #CBD5E1; padding: 6pt; margin: 4pt 0 8pt 0; color: #1f2937; }
blockquote { margin: 4pt 0 8pt 0; padding: 2pt 8pt; border-left: 2.4pt solid #4AA8FF; color: #3B4A63; font-style: italic; }
ul, ol { margin: 2pt 0 7pt 0; padding-left: 16pt; }
li { margin: 0 0 2.5pt 0; }
li ul, li ol { margin: 1.5pt 0 1.5pt 0; padding-left: 14pt; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 10pt 0; }
th { background-color: #1F4E79; color: #ffffff; font-weight: bold; font-size: 8.4pt; text-align: left; padding: 3.5pt 4.5pt; border: 0.6pt solid #9FB3CC; }
td { font-size: 8.4pt; vertical-align: top; padding: 3.5pt 4.5pt; border: 0.6pt solid #C7D2E0; }
tr { page-break-inside: avoid; }
.tr-even td { background-color: #F5F8FC; }
.td-key { font-weight: bold; color: #1F3864; }
a { color: #0563C1; text-decoration: underline; }
hr { border: 0; border-top: 0.8pt solid #9DB4D6; margin: 8pt 0; }
"""


def _inline_html(text: str) -> str:
    out: List[str] = []
    for t, bold, italic, code, link in parse_inline(text):
        safe = xml_escape(t, {'"': "&quot;"})
        if code:
            safe = f"<code>{safe}</code>"
        if bold:
            safe = f"<b>{safe}</b>"
        if italic:
            safe = f"<i>{safe}</i>"
        if link:
            safe = f'<a href="{xml_escape(link, {chr(34): "&quot;"})}">{safe}</a>'
        out.append(safe)
    return "".join(out)


def _table_html(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    key_col = bool(header) and header[0] in ("Field", "Req Name")
    parts = ["<table><thead><tr>"]
    parts.extend(f"<th>{_inline_html(c)}</th>" for c in header)
    parts.append("</tr></thead><tbody>")
    for idx, row in enumerate(rows):
        cls = ' class="tr-even"' if idx % 2 == 1 else ""
        parts.append(f"<tr{cls}>")
        for col, cell in enumerate(row):
            segments = re.split(r"<br\s*/?>", cell, flags=re.IGNORECASE)
            inner = "<br/>".join(_inline_html(seg.strip()) for seg in segments)
            if key_col and col == 0:
                inner = f'<span class="td-key">{inner}</span>'
            parts.append(f"<td>{inner}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)


def _list_html(items: Sequence[Tuple[int, str, str]]) -> str:
    """Render a flat list of (depth, marker, text) items as nested ul/ol tags."""
    out: List[str] = []
    stack: List[Tuple[int, str]] = []  # (depth, tag) currently open

    def tag_for(marker: str) -> str:
        return "ul" if marker == "\u2022" else "ol"

    for depth, marker, content in items:
        tag = tag_for(marker)
        while stack and stack[-1][0] > depth:
            out.append(f"</li></{stack.pop()[1]}>")
        if not stack or stack[-1][0] < depth:
            out.append(f"<{tag}>")
            stack.append((depth, tag))
        elif stack[-1][1] != tag:
            out.append(f"</li></{stack.pop()[1]}>")
            out.append(f"<{tag}>")
            stack.append((depth, tag))
        else:
            out.append("</li>")
        out.append(f"<li>{_inline_html(content)}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def blocks_to_html(blocks: Sequence[Block]) -> str:
    parts: List[str] = []
    for block in blocks:
        if block.kind == "heading":
            level = min(4, max(1, block.level))
            parts.append(f"<h{level}>{_inline_html(block.text)}</h{level}>")
        elif block.kind == "para":
            parts.append(f"<p>{_inline_html(block.text)}</p>")
        elif block.kind == "quote":
            parts.append(f"<blockquote>{_inline_html(block.text)}</blockquote>")
        elif block.kind == "hr":
            parts.append("<hr/>")
        elif block.kind == "code":
            parts.append(f"<pre>{xml_escape(block.text)}</pre>")
        elif block.kind == "list":
            parts.append(_list_html(block.items))
        elif block.kind == "table":
            parts.append(_table_html(block.header, block.rows))
    return "".join(parts)


def write_pdf(blocks: Sequence[Block], out_path: Path, footer: str) -> bool:
    try:
        import pymupdf  # type: ignore
    except Exception:
        return False

    archive = pymupdf.Archive()
    for name in BODY_FONT_FILES.values():
        candidate = FONT_DIR / name
        if candidate.is_file():
            archive.add(candidate.read_bytes(), name)
    html = blocks_to_html(blocks)
    story = pymupdf.Story(html=f"<body>{html}</body>", user_css=PDF_CSS, archive=archive)
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("a4")
    margin_x, margin_top, margin_bottom = 42, 42, 46
    where = mediabox + (margin_x, margin_top, -margin_x, -margin_bottom)
    more = 1
    guard = 0
    while more and guard < 400:
        dev = writer.begin_page(mediabox)
        more, _filled = story.place(where)
        story.draw(dev)
        writer.end_page()
        guard += 1
    writer.close()
    buf.seek(0)
    doc = pymupdf.open(stream=buf.read(), filetype="pdf")
    total = doc.page_count
    for number, page in enumerate(doc, start=1):
        width = page.rect.width
        text = f"{footer}   |   Page {number} of {total}"
        font_size = 7.5
        text_width = pymupdf.get_text_length(text, fontname="helv", fontsize=font_size)
        x = max(20.0, (width - text_width) / 2)
        page.insert_text((x, page.rect.height - 24), text, fontname="helv", fontsize=font_size, color=(0.35, 0.42, 0.52))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.subset_fonts()
    except Exception:
        pass
    doc.save(str(out_path), garbage=3, deflate=True)
    doc.close()
    return True


# ===========================================================================================
# Entry point
# ===========================================================================================
def export_document(name: str, formats: Sequence[str]) -> List[Path]:
    meta = DOCUMENTS[name]
    md_path = DOCS_DIR / f"{name}.md"
    if not md_path.is_file():
        raise FileNotFoundError(f"{md_path} does not exist")
    blocks = parse_markdown(md_path.read_text(encoding="utf-8"))
    written: List[Path] = []
    if "docx" in formats:
        out = DOCS_DIR / f"{name}.docx"
        write_docx(blocks, out, meta["title"], meta["footer"])
        written.append(out)
    if "pdf" in formats:
        out = DOCS_DIR / f"{name}.pdf"
        if write_pdf(blocks, out, meta["footer"]):
            written.append(out)
        else:
            print(f"  skipped PDF for {name}: PyMuPDF is not installed for this Python (DOCX still written)")
    return written


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export ZIMBA docs to Word and PDF")
    parser.add_argument("--only", action="append", choices=sorted(DOCUMENTS), help="export only this document")
    parser.add_argument("--formats", default="docx,pdf", help="comma-separated formats: docx,pdf (default both)")
    args = parser.parse_args(argv)
    formats = [f.strip().lower() for f in args.formats.split(",") if f.strip()]
    bad = [f for f in formats if f not in ("docx", "pdf")]
    if bad:
        parser.error(f"unknown format(s): {', '.join(bad)}")
    names = args.only or list(DOCUMENTS)
    for name in names:
        written = export_document(name, formats)
        for path in written:
            print(f"wrote {path.relative_to(PROJECT_DIR)} ({path.stat().st_size:,} bytes)")
        if not written and "pdf" in formats:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
