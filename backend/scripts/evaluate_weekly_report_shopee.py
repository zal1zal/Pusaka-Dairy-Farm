"""Run WeeklyReportService on cleaned Pusaka Dairy Farm Shopee weekly metrics.

Maps the primary UMKM Shopee Seller Center export (``shopee_daily`` sheet,
``status_pesanan == 'dibayar'``, excluding ``hari_tidak_lengkap == True`` on
``2026-12-10``) into ``WeeklyReportRequest`` so the Gen AI weekly report
generator can be verified end-to-end on real UMKM KPIs without committing
raw spreadsheet files to git.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.report import ReportPeriod, WeeklyMetrics, WeeklyReportRequest  # noqa: E402
from app.services.ai.weekly_report_service import WeeklyReportService  # noqa: E402


def build_shopee_weekly_request() -> WeeklyReportRequest:
    """Build Week 4 vs Week 3 request from cleaned Shopee ``dibayar`` totals.

    Source: UMKM Pusaka Dairy Farm Shopee Seller Center cleaned workbook
    (2026-11-11 to 2026-12-10; 2026-12-10 excluded as incomplete day).
    Unconnected web-chat and review metrics remain ``None`` per schema contract.
    """
    previous_week = WeeklyMetrics(
        total_visitors=264,       # 2026-11-26..2026-12-02 (pengunjung)
        buy_clicks=233,           # 2026-11-26..2026-12-02 (produk_diklik)
        total_orders=38,          # 2026-11-26..2026-12-02 (pesanan dibayar)
        total_revenue=1932971.0,  # 2026-11-26..2026-12-02 (penjualan_idr dibayar)
    )
    current_week = WeeklyMetrics(
        total_visitors=103,       # 2026-12-03..2026-12-09 (pengunjung)
        buy_clicks=157,           # 2026-12-03..2026-12-09 (produk_diklik)
        total_orders=31,          # 2026-12-03..2026-12-09 (pesanan dibayar)
        total_revenue=2308943.0,  # 2026-12-03..2026-12-09 (penjualan_idr dibayar)
    )
    return WeeklyReportRequest(
        period=ReportPeriod(start=date(2026, 12, 3), end=date(2026, 12, 9)),
        current=current_week,
        previous=previous_week,
    )


def main() -> None:
    service = WeeklyReportService()
    response = service.generate(build_shopee_weekly_request())
    print(response.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

