"""Local loader for the UMKM's Shopee shop statistics export.

The mentor's rule is that the real shop data must never be uploaded to the
repository. This module therefore only reads an .xlsx file that lives
outside the repo (path from an argument or the SHOPEE_STATS_XLSX
environment variable) and turns the daily rows into weekly metrics that
match the WeeklyMetrics schema used by the weekly report. Nothing here
writes into the repo; the CLI writes JSON only to a path the user asks for.

The "Pesanan Dibayar" (paid orders) sheet is used because revenue and
order counts for a performance report should reflect orders that were
actually paid, not merely created. The export starts with a period
summary row whose totals are zero, followed by a repeated header and then
the daily rows, so parsing starts after the last header row and the
misleading summary is ignored.

Only the standard library is used to read the workbook, so no extra
dependency lands in the production requirements for a local-only tool.
"""

from __future__ import annotations

import os
import re
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree

from app.schemas.report import ReportPeriod, WeeklyMetrics

ENV_VAR = "SHOPEE_STATS_XLSX"
DEFAULT_SHEET = "Pesanan Dibayar"

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_THOUSANDS = re.compile(r"^-?\d{1,3}(\.\d{3})+$")


def parse_indonesian_number(value: object) -> float:
    """Parse numbers like '429.985', '53.748,12' or '21,62%'."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("%", "").replace(" ", "")
    if not text or text == "-":
        return 0.0
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif _THOUSANDS.match(text):
        text = text.replace(".", "")
    return float(text)


def _column_index(cell_ref: str) -> int:
    letters = re.match(r"[A-Z]+", cell_ref).group(0)
    index = 0
    for letter in letters:
        index = index * 26 + (ord(letter) - ord("A") + 1)
    return index - 1


def read_xlsx_sheet(path: Path, sheet_name: str) -> list[list[str | None]]:
    """Read one sheet of an .xlsx file as rows of raw cell strings."""
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in root.findall("m:si", _NS):
                shared.append("".join(node.text or "" for node in item.iterfind(".//m:t", _NS)))

        workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
        rels = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {rel.get("Id"): rel.get("Target") for rel in rels}
        sheet_path = None
        for sheet in workbook.iterfind(".//m:sheet", _NS):
            if sheet.get("name") == sheet_name:
                target = targets[sheet.get(f"{{{_NS['r']}}}id")]
                sheet_path = target if target.startswith("xl/") else f"xl/{target}"
                break
        if sheet_path is None:
            raise ValueError(f"sheet {sheet_name!r} not found in {path.name}")

        root = ElementTree.fromstring(archive.read(sheet_path))
        rows: list[list[str | None]] = []
        for row in root.iterfind(".//m:sheetData/m:row", _NS):
            cells: dict[int, str | None] = {}
            for cell in row.findall("m:c", _NS):
                index = _column_index(cell.get("r"))
                kind = cell.get("t")
                if kind == "inlineStr":
                    cells[index] = "".join(
                        node.text or "" for node in cell.iterfind(".//m:t", _NS))
                    continue
                value_node = cell.find("m:v", _NS)
                if value_node is None or value_node.text is None:
                    cells[index] = None
                elif kind == "s":
                    cells[index] = shared[int(value_node.text)]
                else:
                    cells[index] = value_node.text
            width = max(cells) + 1 if cells else 0
            rows.append([cells.get(i) for i in range(width)])
        return rows


# Column positions in the Shopee daily export.
_COL_DATE = 0
_COL_REVENUE = 1
_COL_ORDERS = 2
_COL_PRODUCT_CLICKS = 4
_COL_VISITORS = 5
_COL_CANCELLED_ORDERS = 7
_COL_BUYERS = 11
_COL_NEW_BUYERS = 12


def daily_rows(rows: list[list[str | None]]) -> list[dict]:
    """Extract daily records, skipping the zero period-summary row."""
    header_positions = [i for i, row in enumerate(rows)
                        if row and (row[0] or "").strip() == "Tanggal"]
    if not header_positions:
        raise ValueError("header row 'Tanggal' not found")
    records = []
    for row in rows[header_positions[-1] + 1:]:
        if not row or not row[_COL_DATE]:
            continue
        try:
            day = datetime.strptime(str(row[_COL_DATE]).strip(), "%d-%m-%Y").date()
        except ValueError:
            continue  # period summary or other non-daily row

        def num(col: int) -> float:
            return parse_indonesian_number(row[col] if col < len(row) else None)

        records.append({
            "date": day,
            "revenue": num(_COL_REVENUE),
            "orders": int(num(_COL_ORDERS)),
            "product_clicks": int(num(_COL_PRODUCT_CLICKS)),
            "visitors": int(num(_COL_VISITORS)),
            "cancelled_orders": int(num(_COL_CANCELLED_ORDERS)),
            "buyers": int(num(_COL_BUYERS)),
            "new_buyers": int(num(_COL_NEW_BUYERS)),
        })
    return records


def aggregate_weekly(records: list[dict]) -> list[dict]:
    """Group daily records by ISO week into WeeklyMetrics-shaped dicts."""
    weeks: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for record in records:
        iso = record["date"].isocalendar()
        weeks[(iso[0], iso[1])].append(record)

    result = []
    for (iso_year, iso_week) in sorted(weeks):
        days = sorted(weeks[(iso_year, iso_week)], key=lambda r: r["date"])
        metrics = WeeklyMetrics(
            total_visitors=sum(d["visitors"] for d in days),
            total_orders=sum(d["orders"] for d in days),
            total_revenue=sum(d["revenue"] for d in days),
        )
        period = ReportPeriod(start=days[0]["date"], end=days[-1]["date"])
        result.append({
            "iso_year": iso_year,
            "iso_week": iso_week,
            "period": period.model_dump(mode="json"),
            "metrics": metrics.model_dump(mode="json"),
            "detail": {
                "days": len(days),
                "product_clicks": sum(d["product_clicks"] for d in days),
                "cancelled_orders": sum(d["cancelled_orders"] for d in days),
                "buyers": sum(d["buyers"] for d in days),
                "new_buyers": sum(d["new_buyers"] for d in days),
            },
        })
    return result


def load_weekly_metrics(path: Path | None = None,
                        sheet_name: str = DEFAULT_SHEET) -> dict:
    """Load weekly metrics from an export kept outside the repository."""
    if path is None:
        env_path = os.environ.get(ENV_VAR)
        if not env_path:
            raise ValueError(
                f"path to the Shopee export is required (argument or {ENV_VAR})")
        path = Path(env_path)
    records = daily_rows(read_xlsx_sheet(Path(path), sheet_name))
    return {
        "source_sheet": sheet_name,
        "days": len(records),
        "period": {
            "start": min(r["date"] for r in records).isoformat(),
            "end": max(r["date"] for r in records).isoformat(),
        } if records else None,
        "weeks": aggregate_weekly(records),
    }
