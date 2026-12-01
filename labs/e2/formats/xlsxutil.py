"""Minimal .xlsx read/write using only the standard library (zipfile + XML).

The files in this lab are synthetic Office Open XML spreadsheets with two
sheets at most, shared strings, and numbers. This is not a general Excel
library: charts, formulas, dates-as-styles (we store date serials as plain
numbers) and rich text are out of scope.
"""

from __future__ import annotations

import re
import zipfile
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
COL = re.compile(r"^([A-Z]+)")


def _col_index(cell_ref: str) -> int:
    letters = COL.match(cell_ref or "A")
    s = letters.group(1) if letters else "A"
    n = 0
    for ch in s:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def write_xlsx(path: Path, sheets: dict[str, list[list[object]]]) -> Path:
    """Write {sheet_name: rows} to path. Each row is a list of str|int|float|None."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    names = list(sheets.keys())
    # shared strings
    strings: list[str] = []
    index: dict[str, int] = {}

    def sid(text: str) -> int:
        if text not in index:
            index[text] = len(strings)
            strings.append(text)
        return index[text]

    sheet_xml = []
    for name in names:
        rows = sheets[name]
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>',
        ]
        for r_i, row in enumerate(rows, start=1):
            cells = []
            for c_i, value in enumerate(row):
                ref = f"{_col_letter(c_i)}{r_i}"
                if value is None or value == "":
                    continue
                if isinstance(value, bool):
                    cells.append(f'<c r="{ref}" t="b"><v>{1 if value else 0}</v></c>')
                elif isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells.append(f'<c r="{ref}"><v>{value}</v></c>')
                else:
                    cells.append(f'<c r="{ref}" t="s"><v>{sid(str(value))}</v></c>')
            lines.append(f'<row r="{r_i}">{"".join(cells)}</row>')
        lines.append("</sheetData></worksheet>")
        sheet_xml.append("\n".join(lines).encode("utf-8"))

    sst_items = "".join(f'<si><t xml:space="preserve">{_xml(s)}</t></si>' for s in strings)
    sst = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(strings)}" uniqueCount="{len(strings)}">{sst_items}</sst>'
    ).encode("utf-8")

    workbook_sheets = []
    rels_of_wb = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, name in enumerate(names, start=1):
        workbook_sheets.append(
            f'<sheet name="{_xml(name)}" sheetId="{i}" r:id="rId{i}"/>'
        )
        rels_of_wb.append(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
        )
    rels_of_wb.append(
        '<Relationship Id="rIdSst" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" '
        'Target="sharedStrings.xml"/>'
    )
    rels_of_wb.append("</Relationships>")
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(workbook_sheets)}</sheets></workbook>'
    ).encode("utf-8")

    ctypes = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>',
    ]
    for i in range(1, len(names) + 1):
        ctypes.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    ctypes.append("</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    ).encode("utf-8")

    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(ctypes).encode("utf-8"))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(rels_of_wb).encode("utf-8"))
        zf.writestr("xl/sharedStrings.xml", sst)
        for i, xml in enumerate(sheet_xml, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", xml)
    path.write_bytes(buf.getvalue())
    return path


def read_xlsx(path: Path) -> dict[str, list[list[object]]]:
    """Return {sheet_name: rows} with values as str, int, float, or None."""
    path = Path(path)
    with zipfile.ZipFile(path) as zf:
        sst = _shared_strings(zf)
        names = _sheet_names(zf)
        out: dict[str, list[list[object]]] = {}
        for i, name in enumerate(names, start=1):
            xml = zf.read(f"xl/worksheets/sheet{i}.xml")
            out[name] = _parse_sheet(xml, sst)
        return out


def _shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    values = []
    for si in root.findall("m:si", NS):
        texts = [t.text or "" for t in si.iterfind(".//m:t", NS)]
        values.append("".join(texts))
    return values


def _sheet_names(zf: zipfile.ZipFile) -> list[str]:
    root = ET.fromstring(zf.read("xl/workbook.xml"))
    return [el.get("name") or f"Sheet{i}" for i, el in enumerate(root.findall("m:sheets/m:sheet", NS), start=1)]


def _parse_sheet(xml: bytes, sst: list[str]) -> list[list[object]]:
    root = ET.fromstring(xml)
    rows: list[list[object]] = []
    for row_el in root.findall("m:sheetData/m:row", NS):
        cells: dict[int, object] = {}
        max_i = -1
        for c in row_el.findall("m:c", NS):
            ref = c.get("r") or "A1"
            i = _col_index(ref)
            max_i = max(max_i, i)
            typ = c.get("t")
            v_el = c.find("m:v", NS)
            raw = v_el.text if v_el is not None else None
            if typ == "s":
                cells[i] = sst[int(raw)] if raw is not None else ""
            elif typ == "b":
                cells[i] = raw in ("1", "true")
            elif raw is None:
                cells[i] = None
            else:
                cells[i] = int(raw) if re.fullmatch(r"-?\d+", raw) else float(raw)
        width = max_i + 1 if max_i >= 0 else 0
        rows.append([cells.get(i) for i in range(width)])
    return rows


def _col_letter(i: int) -> str:
    n = i + 1
    out = []
    while n:
        n, rem = divmod(n - 1, 26)
        out.append(chr(65 + rem))
    return "".join(reversed(out))


def _xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
