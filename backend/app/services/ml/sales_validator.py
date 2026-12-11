"""Validasi file upload penjualan (export Shopee mentah .xlsx atau CSV bersih).

Dipakai oleh api/v1/sales.py sebelum sales_processor. Mengembalikan daftar
error yang ramah pengguna; list kosong berarti file valid.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

import pandas as pd

STATUS_SHEETS = {
    "Pesanan Dibuat": "dibuat",
    "Pesanan Siap Dikirim": "siap_dikirim",
    "Pesanan Dibayar": "dibayar",
}
RAW_REQUIRED_HEADERS = [
    "Tanggal", "Total Penjualan (IDR)", "Total Pesanan",
    "Produk Diklik", "Total Pengunjung",
]
CLEAN_REQUIRED_COLUMNS = [
    "tanggal", "status_pesanan", "penjualan_idr", "pesanan",
    "produk_diklik", "pengunjung",
]
VALID_STATUS = set(STATUS_SHEETS.values())
DATE_RE = re.compile(r"^\d{2}-\d{2}-\d{4}$")
MAX_BYTES = 5 * 1024 * 1024


@dataclass
class ValidationResult:
    file_type: str | None = None  # "shopee_raw" | "clean_csv"
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_sales_file(filename: str, content: bytes) -> ValidationResult:
    res = ValidationResult()
    name = (filename or "").lower()
    if not content:
        res.errors.append("File kosong.")
        return res
    if len(content) > MAX_BYTES:
        res.errors.append("Ukuran file melebihi 5 MB.")
        return res
    if name.endswith(".xlsx"):
        _validate_raw_xlsx(content, res)
    elif name.endswith(".csv"):
        _validate_clean_csv(content, res)
    else:
        res.errors.append("Format tidak didukung. Unggah .xlsx (export Shopee) atau .csv.")
    return res


def _validate_raw_xlsx(content: bytes, res: ValidationResult) -> None:
    res.file_type = "shopee_raw"
    try:
        sheets = pd.read_excel(io.BytesIO(content), sheet_name=None, header=None, dtype=str)
    except Exception:
        res.errors.append("File Excel tidak bisa dibaca atau rusak.")
        return
    missing = [s for s in STATUS_SHEETS if s not in sheets]
    if missing:
        res.errors.append("Sheet wajib tidak ditemukan: " + ", ".join(missing)
                          + ". Pastikan file adalah export 'Statistik Toko' Shopee.")
        return
    for sheet in STATUS_SHEETS:
        df = sheets[sheet]
        header = [str(x).strip() for x in df.iloc[0].tolist()] if len(df) else []
        lost = [h for h in RAW_REQUIRED_HEADERS if h not in header]
        if lost:
            res.errors.append(f"Sheet '{sheet}': kolom hilang: {', '.join(lost)}.")
            continue
        dates = df.iloc[:, 0].dropna().astype(str).str.strip()
        daily = dates[dates.str.match(DATE_RE)]
        if daily.empty:
            res.errors.append(f"Sheet '{sheet}': tidak ada baris bertanggal format dd-mm-yyyy.")
            continue
        bad = pd.to_datetime(daily, format="%d-%m-%Y", errors="coerce").isna()
        if bad.any():
            res.errors.append(f"Sheet '{sheet}': tanggal tidak valid: {', '.join(daily[bad].head(5))}.")


def _validate_clean_csv(content: bytes, res: ValidationResult) -> None:
    res.file_type = "clean_csv"
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception:
        res.errors.append("File CSV tidak bisa dibaca.")
        return
    if df.empty:
        res.errors.append("CSV tidak berisi baris data.")
        return
    lost = [c for c in CLEAN_REQUIRED_COLUMNS if c not in df.columns]
    if lost:
        res.errors.append("Kolom wajib hilang: " + ", ".join(lost) + ".")
        return
    dt = pd.to_datetime(df["tanggal"], format="%Y-%m-%d", errors="coerce")
    if dt.isna().any():
        res.errors.append("Format tanggal salah (harus YYYY-MM-DD) pada baris: "
                          + ", ".join(str(i + 2) for i in df.index[dt.isna()][:5]) + ".")
    bad_status = set(df["status_pesanan"].dropna().unique()) - VALID_STATUS
    if bad_status:
        res.errors.append("Nilai status_pesanan tidak dikenal: " + ", ".join(map(str, bad_status))
                          + f". Gunakan: {', '.join(sorted(VALID_STATUS))}.")
    for c in CLEAN_REQUIRED_COLUMNS[2:]:
        num = pd.to_numeric(df[c], errors="coerce")
        if num.isna().any():
            res.errors.append(f"Kolom '{c}' berisi nilai non-angka.")
        elif (num < 0).any():
            res.errors.append(f"Kolom '{c}' berisi nilai negatif.")
    if "is_synthetic" in df.columns and df["is_synthetic"].astype(str).str.lower().isin(["true", "1"]).any():
        res.warnings.append("File berisi data SINTETIS (bukan data penjualan asli).")
