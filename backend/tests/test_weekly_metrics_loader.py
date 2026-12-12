"""Loader tests use a tiny synthetic export, never the real shop data."""

import zipfile
from datetime import date
from pathlib import Path

import pytest

from app.services.ai.weekly_metrics_loader import (
    aggregate_weekly,
    daily_rows,
    load_weekly_metrics,
    parse_indonesian_number,
)

HEADER = ["Tanggal", "Total Penjualan (IDR)", "Total Pesanan",
          "Penjualan per Pesanan", "Produk Diklik", "Total Pengunjung",
          "Tingkat Konversi Pesanan", "Pesanan Dibatalkan",
          "Penjualan Dibatalkan", "Pesanan Dikembalikan",
          "Penjualan Dikembalikan", "Pembeli", "Total Pembeli Baru",
          "Total Pembeli Saat Ini", "Total Potensi Pembeli",
          "Tingkat Pembelian Berulang"]


def _row(day, revenue, orders, clicks, visitors, cancelled, buyers, new):
    return [day, revenue, orders, "0,00", clicks, visitors, "0,00%",
            cancelled, "0", "0", "0", buyers, new, "0", "0", "0,00%"]


SYNTHETIC_ROWS = [
    HEADER,
    _row("01-01-2026-31-01-2026", "0", "0", "0", "0", "0", "0", "0"),
    [None] * 16,
    HEADER,
    _row("05-01-2026", "1.250.000", "10", "40", "30", "1", "9", "4"),
    _row("06-01-2026", "750.500,50", "5", "20", "18", "0", "5", "2"),
    _row("12-01-2026", "500.000", "4", "15", "12", "2", "4", "1"),
]


def _write_xlsx(path: Path, rows) -> None:
    """Write a minimal inline-string workbook the loader can read."""
    def cell(ref, value):
        if value is None:
            return f'<c r="{ref}"/>'
        return (f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>')

    sheet_rows = []
    for r, row in enumerate(rows, start=1):
        cells = "".join(
            cell(f"{chr(65 + c) if c < 26 else 'A' + chr(65 + c - 26)}{r}", v)
            for c, v in enumerate(row))
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rns = ('xmlns:r="http://schemas.openxmlformats.org/officeDocument/'
           '2006/relationships"')
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "xl/workbook.xml",
            f'<workbook {ns} {rns}><sheets>'
            '<sheet name="Pesanan Dibayar" sheetId="1" r:id="rId1"/>'
            "</sheets></workbook>")
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>")
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            f"<worksheet {ns}><sheetData>{''.join(sheet_rows)}</sheetData>"
            "</worksheet>")


def test_parse_indonesian_number():
    assert parse_indonesian_number("429.985") == 429985
    assert parse_indonesian_number("53.748,12") == pytest.approx(53748.12)
    assert parse_indonesian_number("21,62%") == pytest.approx(21.62)
    assert parse_indonesian_number("8") == 8
    assert parse_indonesian_number("-1") == -1
    assert parse_indonesian_number(None) == 0
    assert parse_indonesian_number(12.5) == 12.5


def test_daily_rows_skip_zero_summary():
    records = daily_rows(SYNTHETIC_ROWS)
    assert [r["date"] for r in records] == [
        date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 12)]
    assert records[0]["revenue"] == 1250000
    assert records[1]["revenue"] == pytest.approx(750500.50)


def test_aggregate_weekly_groups_by_iso_week():
    weeks = aggregate_weekly(daily_rows(SYNTHETIC_ROWS))
    assert len(weeks) == 2
    first, second = weeks
    assert (first["iso_year"], first["iso_week"]) == (2026, 2)
    assert first["period"] == {"start": "2026-01-05", "end": "2026-01-06"}
    assert first["metrics"]["total_orders"] == 15
    assert first["metrics"]["total_visitors"] == 48
    assert first["metrics"]["total_revenue"] == pytest.approx(2000500.50)
    # Metrics the export cannot supply stay null, never estimated.
    assert first["metrics"]["total_chat_sessions"] is None
    assert first["detail"]["cancelled_orders"] == 1
    assert second["metrics"]["total_orders"] == 4


def test_load_weekly_metrics_from_xlsx(tmp_path):
    export = tmp_path / "synthetic-export.xlsx"
    _write_xlsx(export, SYNTHETIC_ROWS)
    result = load_weekly_metrics(export)
    assert result["days"] == 3
    assert result["period"] == {"start": "2026-01-05", "end": "2026-01-12"}
    assert len(result["weeks"]) == 2


def test_load_requires_path(monkeypatch):
    monkeypatch.delenv("SHOPEE_STATS_XLSX", raising=False)
    with pytest.raises(ValueError):
        load_weekly_metrics()
