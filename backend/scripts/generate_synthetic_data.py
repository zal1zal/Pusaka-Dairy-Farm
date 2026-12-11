"""Generate data/synthetic/sample_sales.csv (DATA SINTETIS, bukan data asli).

Format = shopee_daily (tanggal x status_pesanan). Parameter dikalibrasi kasar
dari ringkasan export Shopee 11 Nov-10 Des 2026 (rata-rata ~25 pengunjung,
~5 pesanan, AOV ~Rp61 rb), tanpa menyalin baris asli.
Jalankan: python backend/scripts/generate_synthetic_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED, START, DAYS = 2026, "2026-09-01", 90
OUT = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "sample_sales.csv"
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
DOW_MULT = [1.0, 0.95, 1.0, 1.05, 1.1, 1.25, 1.2]


def main():
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(START, periods=DAYS, freq="D")
    rows = []
    for i, t in enumerate(dates):
        trend = 1 + 0.004 * i
        visitors = rng.poisson(25 * DOW_MULT[t.dayofweek] * trend)
        clicks = rng.binomial(max(visitors * 2, 1), 0.55)
        orders = rng.binomial(clicks, 0.18) if clicks else 0
        aov = rng.normal(60000, 7000)
        cancel = rng.binomial(orders + 1, 0.08)
        base = dict(tanggal=t.strftime("%Y-%m-%d"), hari=HARI[t.dayofweek],
                    is_weekend=t.dayofweek >= 5, pengunjung=visitors, produk_diklik=clicks)
        for status, keep in (("dibuat", 1.0), ("siap_dikirim", 0.96), ("dibayar", 0.93)):
            o = orders if status == "dibuat" else rng.binomial(orders, keep)
            sales = round(o * aov / 1) if o else 0
            rows.append({**base, "status_pesanan": status,
                         "penjualan_idr": int(sales), "pesanan": int(o),
                         "aov_idr": round(sales / o, 2) if o else 0.0,
                         "konversi_pct": round(100 * o / clicks, 2) if clicks else 0.0,
                         "pesanan_batal": int(cancel),
                         "penjualan_batal_idr": int(cancel * aov),
                         "is_synthetic": True})
    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{len(df)} baris -> {OUT}")


if __name__ == "__main__":
    main()
