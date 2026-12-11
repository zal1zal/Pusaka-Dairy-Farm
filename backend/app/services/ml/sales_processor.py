"""Parsing & agregasi data penjualan untuk Dashboard Hasil Penjualan.

parse_shopee_raw / parse_clean_csv -> DataFrame panjang (tanggal x status)
build_sales_summary -> dict sesuai contracts/examples/sales/sales_summary_response.json
"""
from __future__ import annotations

import io
import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .sales_validator import STATUS_SHEETS

DATE_RE = re.compile(r"^\d{2}-\d{2}-\d{4}$")
RENAME = {
    "Total Penjualan (IDR)": "penjualan_idr", "Total Pesanan": "pesanan",
    "Penjualan per Pesanan": "aov_idr", "Produk Diklik": "produk_diklik",
    "Total Pengunjung": "pengunjung", "Tingkat Konversi Pesanan": "konversi_pct",
    "Pesanan Dibatalkan": "pesanan_batal", "Penjualan Dibatalkan": "penjualan_batal_idr",
    "Pesanan Dikembalikan": "pesanan_retur", "Penjualan Dikembalikan": "penjualan_retur_idr",
    "Pembeli": "pembeli", "Total Pembeli Baru": "pembeli_baru",
    "Total Pembeli Saat Ini": "pembeli_lama", "Total Potensi Pembeli": "potensi_pembeli",
    "Tingkat Pembelian Berulang": "repeat_rate_pct",
}
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
STATUS_ORDER = ["dibuat", "siap_dikirim", "dibayar"]
CORE = ["penjualan_idr", "pesanan", "produk_diklik", "pengunjung"]


def parse_id_number(v) -> float:
    """'1.076.468' -> 1076468 ; '53.748,12' -> 53748.12 ; '21,62%' -> 21.62"""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    s = str(v).strip().replace("%", "").replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return np.nan


def parse_shopee_raw(content: bytes) -> pd.DataFrame:
    sheets = pd.read_excel(io.BytesIO(content), sheet_name=list(STATUS_SHEETS),
                           header=None, dtype=str)
    rows = []
    for sheet, status in STATUS_SHEETS.items():
        df = sheets[sheet]
        header = [str(x).strip() for x in df.iloc[0]]
        for _, r in df.iterrows():
            t = str(r.iloc[0]).strip()
            if not DATE_RE.match(t):
                continue
            rec = {"tanggal": pd.to_datetime(t, format="%d-%m-%Y"), "status_pesanan": status}
            for h, v in zip(header[1:], r.iloc[1:]):
                if h in RENAME:
                    rec[RENAME[h]] = parse_id_number(v)
            rows.append(rec)
    return _finalize(pd.DataFrame(rows))


def parse_clean_csv(content: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(content))
    df["tanggal"] = pd.to_datetime(df["tanggal"], format="%Y-%m-%d")
    return _finalize(df)


def _finalize(df: pd.DataFrame) -> pd.DataFrame:
    for c in CORE:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    for c in ("pesanan_batal", "penjualan_batal_idr"):
        if c not in df.columns:
            df[c] = 0.0
    df["hari_tidak_lengkap"] = df[CORE].sum(axis=1) == 0
    return df.sort_values(["status_pesanan", "tanggal"]).reset_index(drop=True)


def _r(x, nd=2):
    return None if x is None or pd.isna(x) else round(float(x), nd)


def build_sales_summary(df: pd.DataFrame, status: str = "dibuat",
                        is_synthetic: bool = False) -> dict:
    """status = basis KPI/tren (default 'dibuat', sesuai metrik utama Shopee)."""
    excluded = sorted(df.loc[df.hari_tidak_lengkap, "tanggal"].dt.strftime("%Y-%m-%d").unique())
    eff = df[~df.hari_tidak_lengkap]
    d = eff[eff.status_pesanan == status].sort_values("tanggal")
    n = len(d)
    tot = d[CORE + ["pesanan_batal", "penjualan_batal_idr"]].sum()

    kpi = {
        "total_penjualan_idr": _r(tot.penjualan_idr, 0),
        "total_pesanan": int(tot.pesanan),
        "total_pengunjung": int(tot.pengunjung),
        "total_produk_diklik": int(tot.produk_diklik),
        "aov_idr": _r(tot.penjualan_idr / tot.pesanan if tot.pesanan else None, 0),
        "konversi_klik_pct": _r(100 * tot.pesanan / tot.produk_diklik if tot.produk_diklik else None),
        "konversi_pengunjung_pct": _r(100 * tot.pesanan / tot.pengunjung if tot.pengunjung else None),
        "rata2_penjualan_harian_idr": _r(tot.penjualan_idr / n if n else None, 0),
        "rata2_pesanan_harian": _r(tot.pesanan / n if n else None),
        "pesanan_batal": int(tot.pesanan_batal),
        "penjualan_batal_idr": _r(tot.penjualan_batal_idr, 0),
    }

    tren = [{
        "tanggal": r.tanggal.strftime("%Y-%m-%d"),
        "penjualan_idr": _r(r.penjualan_idr, 0),
        "pesanan": int(r.pesanan),
        "pengunjung": int(r.pengunjung),
        "produk_diklik": int(r.produk_diklik),
    } for r in d.itertuples()]

    dw = d.assign(dow=d.tanggal.dt.dayofweek).groupby("dow").agg(
        jumlah_hari=("tanggal", "count"), penjualan=("penjualan_idr", "mean"),
        pesanan=("pesanan", "mean"), pengunjung=("pengunjung", "mean"))
    pola = [{"hari": HARI[i], "jumlah_hari": int(r.jumlah_hari),
             "rata2_penjualan_idr": _r(r.penjualan, 0), "rata2_pesanan": _r(r.pesanan),
             "rata2_pengunjung": _r(r.pengunjung)} for i, r in dw.iterrows()]

    agg = eff.groupby("status_pesanan")[["pesanan", "penjualan_idr"]].sum()
    funnel, base = [], None
    for s in STATUS_ORDER:
        if s not in agg.index:
            continue
        p = int(agg.loc[s, "pesanan"])
        base = base or p
        funnel.append({"status": s, "pesanan": p, "penjualan_idr": _r(agg.loc[s, "penjualan_idr"], 0),
                       "persen_dari_dibuat": _r(100 * p / base if base else None)})

    insights = []
    if pola:
        best = max(pola, key=lambda x: x["rata2_penjualan_idr"] or 0)
        insights.append(f"Rata-rata penjualan tertinggi pada hari {best['hari']}.")
    zero = d[(d.penjualan_idr == 0)]
    if len(zero):
        insights.append(f"{len(zero)} hari lengkap tanpa penjualan: "
                        + ", ".join(zero.tanggal.dt.strftime("%Y-%m-%d")) + ".")
    if len(funnel) == 3:
        insights.append(f"{funnel[2]['persen_dari_dibuat']}% pesanan dibuat sampai dibayar.")

    return {
        "meta": {
            "sumber": "shopee",
            "is_synthetic": bool(is_synthetic),
            "basis_status": status,
            "periode_mulai": d.tanggal.min().strftime("%Y-%m-%d") if n else None,
            "periode_selesai": d.tanggal.max().strftime("%Y-%m-%d") if n else None,
            "jumlah_hari_efektif": n,
            "tanggal_dikecualikan": excluded,
            "definisi_konversi": "pesanan / produk diklik (definisi Shopee)",
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "kpi": kpi,
        "tren_harian": tren,
        "pola_hari": pola,
        "funnel_status": funnel,
        "insights": insights,
    }
