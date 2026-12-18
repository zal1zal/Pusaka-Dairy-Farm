"""Dashboard Penjualan Shopee — Pusaka Dairy Farm
Jalankan: python -m streamlit run app.py
Input: pusaka_shopee_clean.xlsx (output notebook 01, sheet `daily` dan `sumber`)
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from sales_forecaster import SalesForecastBundle, SalesDataValidationError

HERE = Path(__file__).parent
LOGO = HERE / "logo.png"

st.set_page_config(page_title="Dashboard Penjualan · Pusaka Farm",
                   page_icon=str(LOGO) if LOGO.exists() else None, layout="wide")
st.markdown(f"<style>{(HERE / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# Token warna untuk grafik. Plotly tidak bisa membaca variabel CSS, jadi nilainya
# disalin dari :root di style.css (hex dari oklch yang sama).
TOKENS = {
    "paper": "#FAF8F3", "ink": "#1F2B2A", "ink2": "#3A4846", "muted": "#66726F", "rule": "#DEDAD0",
    "accent": "#368B84", "accent_soft": "#A9CFCB", "warn": "#B07A2A",
}
FONT = "Plus Jakarta Sans, system-ui, sans-serif"
URUTAN_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_STATUS = {"dibuat": "Pesanan dibuat", "siap_dikirim": "Siap dikirim", "dibayar": "Dibayar"}
UKURAN = {"Penjualan": "penjualan_idr", "Pesanan": "pesanan", "Pengunjung": "pengunjung"}


def rupiah(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def d1(x):
    """Satu angka desimal dengan koma (gaya Indonesia)."""
    return f"{x:.1f}".replace(".", ",")


def persen_ubah(baru, lama):
    return None if not lama else f"{(baru - lama) / lama * 100:+.0f}%"


def rapikan(fig, tinggi=320):
    fig.update_layout(
        height=tinggi, margin=dict(l=8, r=8, t=8, b=8), font=dict(family=FONT, color=TOKENS["ink2"], size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode="x unified",
        legend=dict(orientation="h", y=-0.18, title=None), showlegend=True,
    )
    fig.update_xaxes(showgrid=False, linecolor=TOKENS["rule"], tickfont=dict(color=TOKENS["muted"]))
    fig.update_yaxes(gridcolor=TOKENS["rule"], zeroline=False, tickfont=dict(color=TOKENS["muted"]))
    return fig


def daftar(poin, kelas="temuan"):
    st.markdown(f'<ul class="{kelas}">' + "".join(f"<li>{p}</li>" for p in poin) + "</ul>", unsafe_allow_html=True)


def catatan(teks, awas=False):
    st.markdown(f'<p class="catatan{" awas" if awas else ""}">{teks}</p>', unsafe_allow_html=True)


@st.cache_data
def baca_data(file):
    xl = pd.ExcelFile(file)
    sheets = set(xl.sheet_names)
    daily_sheet = (
        "daily"
        if "daily" in sheets
        else ("shopee_daily" if "shopee_daily" in sheets else None)
    )
    sumber_sheet = (
        "sumber"
        if "sumber" in sheets
        else ("asal_penjualan" if "asal_penjualan" in sheets else None)
    )
    if not daily_sheet or not sumber_sheet:
        raise ValueError(
            f"Sheet tidak ditemukan (tersedia: {xl.sheet_names}; "
            "harus berisi 'daily'/'shopee_daily' dan 'sumber'/'asal_penjualan')."
        )
    daily = pd.read_excel(xl, sheet_name=daily_sheet)
    sumber = pd.read_excel(xl, sheet_name=sumber_sheet)
    daily["tanggal"] = pd.to_datetime(daily["tanggal"])
    sumber["tanggal"] = pd.to_datetime(sumber["tanggal"])
    return daily, sumber


@st.cache_data(show_spinner="Melatih model prediksi...")
def buat_prediksi(daily, status):
    """Latih model forecasting (sales_forecaster.py) untuk satu status, lalu prediksi 7 hari."""
    bundle = SalesForecastBundle(horizon=7, statuses=(status,)).fit(daily)
    hasil = {}
    for target in ("penjualan_idr", "pesanan"):
        m = bundle.models[(status, target)]
        hasil[target] = {"prediksi": bundle.predict(status, target), "model": m.model_name,
                         "mae": m.cv_metrics["mae"], "benchmark": pd.DataFrame(m.benchmark_table)}
    return hasil


# ================= SIDEBAR =================
if LOGO.exists():
    st.sidebar.image(str(LOGO), width=120)
st.sidebar.caption("Dashboard penjualan Shopee untuk pemilik usaha")

file = st.sidebar.file_uploader("1. Upload data (.xlsx)", type="xlsx",
                                help="File hasil cleaning: pusaka_shopee_clean.xlsx")
if file is None:
    st.title("Dashboard penjualan Shopee")
    st.markdown("Upload **pusaka_shopee_clean.xlsx** di panel kiri untuk mulai.")
    catatan("Isinya: ringkasan penjualan, tren harian, hari paling ramai, di mana calon pembeli berhenti, "
            "dari mana penjualan datang, prediksi 7 hari, dan data harian yang bisa ditelusuri.")
    st.stop()

try:
    daily, sumber = baca_data(file)
except ImportError as e:
    st.error(f"Ada library yang belum terpasang atau versinya terlalu lama. Detail: {e}")
    st.stop()
except ValueError as e:
    st.error(f"Sheet daily atau sumber tidak ditemukan. Pastikan file adalah hasil notebook 01. Detail: {e}")
    st.stop()
except Exception as e:
    st.error(f"File tidak bisa dibaca. Detail: {e}")
    st.stop()

tgl_min, tgl_max = daily["tanggal"].min().date(), daily["tanggal"].max().date()
rentang = st.sidebar.date_input("2. Periode", value=(tgl_min, tgl_max), min_value=tgl_min, max_value=tgl_max)
if len(rentang) != 2:
    st.warning("Pilih tanggal awal dan tanggal akhir di kalender.")
    st.stop()
awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])

status = st.sidebar.radio("3. Status pesanan", list(NAMA_STATUS), format_func=NAMA_STATUS.get,
                          help="Dibuat: pesanan masuk. Siap dikirim: sudah diproses. Dibayar: uang sudah diterima.")

with st.sidebar.expander("Arti istilah"):
    st.markdown("""
- **Pengunjung**: orang yang membuka toko pada hari itu.
- **Produk diklik**: berapa kali halaman produk dibuka.
- **Konversi**: dari 100 klik produk, berapa yang jadi pesanan.
- **Rata-rata per pesanan**: nilai belanja rata-rata satu pesanan.
- **Pelanggan lama**: pembeli yang sudah pernah membeli sebelumnya.
""")

data = daily[(daily["status_pesanan"] == status) & daily["tanggal"].between(awal, akhir)].sort_values("tanggal")
if data.empty:
    st.warning("Tidak ada data pada periode ini. Coba perlebar periode.")
    st.stop()
sumber_p = sumber[sumber["tanggal"].between(awal, akhir)]

# ================= HEADER & KPI =================
st.title("Dashboard penjualan Shopee")
st.caption(f"{awal:%d %b %Y} sampai {akhir:%d %b %Y}, {len(data)} hari, status {NAMA_STATUS[status].lower()}")

tengah = len(data) // 2
p1, p2 = data.iloc[:tengah], data.iloc[tengah:]
total_jual, total_pesanan = data["penjualan_idr"].sum(), data["pesanan"].sum()
total_klik, total_kunjung = data["produk_diklik"].sum(), data["pengunjung"].sum()
aov = total_jual / total_pesanan if total_pesanan else 0
konversi = total_pesanan / total_klik * 100 if total_klik else 0
batal = data["pesanan_batal"].sum()
rasio_batal = batal / (total_pesanan + batal) * 100 if (total_pesanan + batal) else 0
baru, lama = data["pembeli_baru"].sum(), data["pembeli_lama"].sum()

with st.container(border=True):
    k = st.columns(4)
    k[0].metric("Total penjualan", rupiah(total_jual), persen_ubah(p2["penjualan_idr"].mean(), p1["penjualan_idr"].mean()),
                help="Perubahan: rata-rata harian paruh kedua periode dibanding paruh pertama")
    k[1].metric("Total pesanan", f"{total_pesanan:.0f}", persen_ubah(p2["pesanan"].mean(), p1["pesanan"].mean()))
    k[2].metric("Rata-rata per pesanan", rupiah(aov), persen_ubah(
        p2["penjualan_idr"].sum() / max(p2["pesanan"].sum(), 1), p1["penjualan_idr"].sum() / max(p1["pesanan"].sum(), 1)))
    k[3].metric("Konversi klik ke pesanan", f"{d1(konversi)}%", help="Pesanan dibagi produk diklik (definisi Shopee)")
    k2 = st.columns(4)
    k2[0].metric("Penjualan per hari", rupiah(data["penjualan_idr"].mean()))
    k2[1].metric("Pengunjung per hari", f"{data['pengunjung'].mean():.0f}",
                 persen_ubah(p2["pengunjung"].mean(), p1["pengunjung"].mean()))
    k2[2].metric("Pesanan dibatalkan", f"{batal:.0f} ({rasio_batal:.0f}%)", help="Persentase dari pesanan masuk + batal")
    k2[3].metric("Pembeli baru", f"{baru:.0f} dari {baru + lama:.0f}")
    st.caption("Angka perubahan membandingkan paruh kedua periode dengan paruh pertama.")

# ================= TEMUAN =================
pola = data.groupby("hari")[["penjualan_idr", "pesanan", "pengunjung", "produk_diklik"]].mean().reindex(URUTAN_HARI)
pola_ada = pola.dropna()
hari_laris, hari_sepi = pola_ada["penjualan_idr"].idxmax(), pola_ada["penjualan_idr"].idxmin()
wk = data.groupby("is_weekend")[["pesanan", "pengunjung"]].mean()
terbaik = data.loc[data["penjualan_idr"].idxmax()]
nol = data[data["penjualan_idr"] == 0]
s_tot = sumber_p.groupby("sumber")["penjualan_idr"].sum()
s_top = s_tot.idxmax() if s_tot.sum() else None

poin = [
    f"Hari paling laris rata-rata hari <b>{hari_laris}</b> ({rupiah(pola_ada.loc[hari_laris, 'penjualan_idr'])}), "
    f"paling sepi hari <b>{hari_sepi}</b> ({rupiah(pola_ada.loc[hari_sepi, 'penjualan_idr'])}).",
    f"Penjualan tertinggi pada <b>{terbaik['tanggal']:%d %b} ({terbaik['hari']})</b>: "
    f"{rupiah(terbaik['penjualan_idr'])} dari {terbaik['pesanan']:.0f} pesanan.",
    f"Dari setiap 100 klik produk, sekitar <b>{konversi:.0f}</b> menjadi pesanan; "
    f"dari 100 pengunjung, sekitar <b>{total_pesanan / max(total_kunjung, 1) * 100:.0f}</b>.",
]
if len(wk) == 2:
    poin.append(f"Akhir pekan rata-rata <b>{wk.loc[True, 'pengunjung']:.0f}</b> pengunjung dan "
                f"<b>{d1(wk.loc[True, 'pesanan'])}</b> pesanan per hari; hari kerja {wk.loc[False, 'pengunjung']:.0f} "
                f"pengunjung dan {d1(wk.loc[False, 'pesanan'])} pesanan.")
if s_top:
    poin.append(f"<b>{s_tot[s_top] / s_tot.sum() * 100:.0f}%</b> penjualan datang dari {s_top.lower()}.")
poin.append(f"<b>{lama / max(baru + lama, 1) * 100:.0f}%</b> pembeli adalah pelanggan lama.")
if len(nol):
    poin.append(f"{len(nol)} hari tanpa penjualan: {', '.join(nol['tanggal'].dt.strftime('%d %b'))}.")

with st.container(border=True):
    st.subheader("Temuan periode ini")
    daftar(poin)

# ================= TABS =================
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Tren harian", "Pola hari", "Perjalanan pembeli",
                                        "Sumber dan pembeli", "Prediksi 7 hari"])

with tab1:
    metrik = st.segmented_control("Ukuran", list(UKURAN), default="Penjualan") or "Penjualan"
    kolom = UKURAN[metrik]
    tren = data[["tanggal", kolom]].copy()
    tren["Rata-rata 7 hari"] = tren[kolom].rolling(7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_bar(x=tren["tanggal"], y=tren[kolom], name=f"{metrik} per hari", marker_color=TOKENS["accent_soft"])
    fig.add_scatter(x=tren["tanggal"], y=tren["Rata-rata 7 hari"], mode="lines", name="Rata-rata 7 hari",
                    line=dict(color=TOKENS["accent"], width=3))
    st.plotly_chart(rapikan(fig, 360), use_container_width=True)
    catatan("Batang: angka per hari. Garis: rata-rata 7 hari, untuk melihat arah tren tanpa terganggu naik-turun harian.")

    st.subheader("Ringkasan per minggu")
    mg = data.set_index("tanggal").resample("W-SUN").agg(
        hari=("pesanan", "size"), penjualan=("penjualan_idr", "sum"), pesanan=("pesanan", "sum"),
        pengunjung=("pengunjung", "sum"), klik=("produk_diklik", "sum")).reset_index()
    mg["Minggu"] = (mg["tanggal"] - pd.Timedelta(days=6)).clip(lower=awal).dt.strftime("%d %b") + " sampai " + \
        mg["tanggal"].clip(upper=akhir).dt.strftime("%d %b")
    mg["Penjualan per hari"] = mg["penjualan"] / mg["hari"]
    mg["Konversi (%)"] = (mg["pesanan"] / mg["klik"].where(mg["klik"] > 0) * 100).round(1)
    st.dataframe(
        mg[["Minggu", "hari", "penjualan", "Penjualan per hari", "pesanan", "pengunjung", "Konversi (%)"]],
        hide_index=True, use_container_width=True,
        column_config={
            "hari": st.column_config.NumberColumn("Jumlah hari"),
            "penjualan": st.column_config.NumberColumn("Penjualan (Rp)", format="localized"),
            "Penjualan per hari": st.column_config.NumberColumn("Penjualan per hari (Rp)", format="localized"),
            "pesanan": st.column_config.NumberColumn("Pesanan"),
            "pengunjung": st.column_config.NumberColumn("Pengunjung"),
        })
    catatan("Minggu pertama dan terakhir bisa kurang dari 7 hari; bandingkan memakai penjualan per hari.")

with tab2:
    pilih = st.segmented_control("Ukuran", list(UKURAN), default="Penjualan", key="pola") or "Penjualan"
    kol = UKURAN[pilih]
    pp = pola.reset_index()
    pp["warna"] = ["Tertinggi" if v == pp[kol].max() else "Hari lain" for v in pp[kol]]
    fig = px.bar(pp, x="hari", y=kol, color="warna", labels={"hari": "", kol: f"Rata-rata {pilih.lower()}", "warna": ""},
                 color_discrete_map={"Tertinggi": TOKENS["accent"], "Hari lain": TOKENS["rule"]})
    st.plotly_chart(rapikan(fig), use_container_width=True)

    tabel_hari = pola.copy()
    tabel_hari["jumlah_data"] = data.groupby("hari").size().reindex(URUTAN_HARI)
    tabel_hari["konversi"] = (tabel_hari["pesanan"] / tabel_hari["produk_diklik"] * 100).round(1)
    st.dataframe(
        tabel_hari.reset_index()[["hari", "jumlah_data", "penjualan_idr", "pesanan", "pengunjung", "konversi"]],
        hide_index=True, use_container_width=True,
        column_config={
            "hari": "Hari", "jumlah_data": st.column_config.NumberColumn("Jumlah data"),
            "penjualan_idr": st.column_config.NumberColumn("Rata-rata penjualan (Rp)", format="localized"),
            "pesanan": st.column_config.NumberColumn("Rata-rata pesanan", format="%.1f"),
            "pengunjung": st.column_config.NumberColumn("Rata-rata pengunjung", format="%.0f"),
            "konversi": st.column_config.NumberColumn("Konversi (%)", format="%.1f"),
        })
    catatan(f"Setiap hari hanya punya sekitar {len(data) // 7} data, jadi pola ini masih perkiraan awal.")

with tab3:
    semua = daily[daily["tanggal"].between(awal, akhir)]
    dibuat = semua[semua["status_pesanan"] == "dibuat"]
    per_status = semua.groupby("status_pesanan")["pesanan"].sum()
    funnel = pd.DataFrame({
        "Tahap": ["Pengunjung", "Produk diklik", "Pesanan dibuat", "Siap dikirim", "Dibayar"],
        "Jumlah": [dibuat["pengunjung"].sum(), dibuat["produk_diklik"].sum(),
                   per_status.get("dibuat", 0), per_status.get("siap_dikirim", 0), per_status.get("dibayar", 0)],
    })
    fig = px.funnel(funnel, x="Jumlah", y="Tahap", color_discrete_sequence=[TOKENS["accent"]])
    st.plotly_chart(rapikan(fig), use_container_width=True)

    klik, buat, bayar = funnel["Jumlah"][1], funnel["Jumlah"][2], funnel["Jumlah"][4]
    a, b, c = st.columns(3)
    a.metric("Klik ke pesanan", f"{buat / klik * 100:.0f}%" if klik else "-", help="Biasanya penurunan terbesar")
    b.metric("Pesanan ke dibayar", f"{bayar / buat * 100:.0f}%" if buat else "-")
    c.metric("Pesanan yang tidak sampai dibayar", f"{buat - bayar:.0f}")
    catatan("Pengunjung dihitung per orang per hari, sedangkan klik dihitung per klik, jadi klik bisa lebih banyak "
            "dari pengunjung. Penurunan terbesar ada di tahap klik ke pesanan: calon pembeli tertarik tetapi belum "
            "yakin. Edukasi produk dan chatbot dirancang untuk menjawab keraguan di tahap ini.")

with tab4:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Dari mana penjualan datang")
        s = s_tot[s_tot > 0].sort_values().reset_index()
        if s.empty:
            catatan("Belum ada penjualan per sumber pada periode ini.")
        else:
            s["persen"] = (s["penjualan_idr"] / s["penjualan_idr"].sum() * 100).round(1).astype(str) + "%"
            fig = px.bar(s, x="penjualan_idr", y="sumber", orientation="h", text="persen",
                         labels={"penjualan_idr": "Penjualan (Rp)", "sumber": ""},
                         color_discrete_sequence=[TOKENS["accent"]])
            st.plotly_chart(rapikan(fig, 260), use_container_width=True)
            kosong = s_tot[s_tot == 0].index.tolist()
            if kosong:
                catatan("Belum menghasilkan penjualan: " + ", ".join(k.lower() for k in kosong) + ".")
    with c2:
        st.subheader("Pembeli baru dan pelanggan lama")
        pb = pd.DataFrame({"jenis": ["Pembeli baru", "Pelanggan lama"], "jumlah": [baru, lama]})
        fig = px.pie(pb, names="jenis", values="jumlah", hole=0.62,
                     color_discrete_sequence=[TOKENS["warn"], TOKENS["accent"]])
        st.plotly_chart(rapikan(fig, 260), use_container_width=True)
        catatan("Dihitung per hari, jadi pelanggan yang membeli di hari berbeda bisa terhitung lebih dari sekali.")

with tab5:
    try:
        ramalan = buat_prediksi(daily, status)
    except SalesDataValidationError as e:
        st.error(f"Prediksi tidak bisa dibuat: {e}")
    else:
        pilih_t = st.segmented_control("Prediksi untuk", ["Penjualan", "Pesanan"], default="Penjualan", key="pred") \
            or "Penjualan"
        target = "penjualan_idr" if pilih_t == "Penjualan" else "pesanan"
        r = ramalan[target]
        pred = r["prediksi"].copy()
        pred["tanggal"] = pd.to_datetime(pred["tanggal"])
        uang = target == "penjualan_idr"

        m1, m2, m3 = st.columns(3)
        total_pred = pred["predicted_value"].sum()
        m1.metric("Total prediksi 7 hari", rupiah(total_pred) if uang else f"{total_pred:.0f} pesanan")
        m2.metric("Model terpilih", r["model"], help="Dipilih otomatis: error terkecil dari 9 model yang diuji")
        m3.metric("Rata-rata meleset per hari", rupiah(r["mae"]) if uang else f"{d1(r['mae'])} pesanan",
                  help="MAE dari pengujian rolling-origin")

        aktual = daily[daily["status_pesanan"] == status].sort_values("tanggal").tail(21)
        fig = go.Figure()
        fig.add_scatter(x=aktual["tanggal"], y=aktual[target], mode="lines+markers", name="Aktual (3 minggu terakhir)",
                        line=dict(color=TOKENS["ink2"], width=2))
        fig.add_scatter(x=pred["tanggal"], y=pred["upper_80"], mode="lines", line=dict(width=0),
                        showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=pred["tanggal"], y=pred["lower_80"], mode="lines", line=dict(width=0), fill="tonexty",
                        fillcolor="rgba(54,139,132,0.16)", name="Rentang 80%")
        fig.add_scatter(x=pred["tanggal"], y=pred["predicted_value"], mode="lines+markers", name="Prediksi",
                        line=dict(color=TOKENS["accent"], dash="dash", width=3))
        st.plotly_chart(rapikan(fig, 360), use_container_width=True)

        tabel = pred[["tanggal", "hari", "predicted_value", "lower_80", "upper_80"]].copy()
        tabel["tanggal"] = tabel["tanggal"].dt.strftime("%d %b")
        fmt = "localized" if uang else "%.1f"
        st.dataframe(tabel, hide_index=True, use_container_width=True, column_config={
            "tanggal": "Tanggal", "hari": "Hari",
            "predicted_value": st.column_config.NumberColumn("Prediksi (Rp)" if uang else "Prediksi", format=fmt),
            "lower_80": st.column_config.NumberColumn("Batas bawah", format=fmt),
            "upper_80": st.column_config.NumberColumn("Batas atas", format=fmt)})
        catatan("Model dilatih dengan data sekitar satu bulan. Pakai prediksi untuk melihat hari yang cenderung ramai "
                "atau sepi, bukan sebagai angka pasti. Prediksi memakai seluruh data status ini, tidak terpengaruh "
                "filter periode.", awas=True)
        with st.expander("Perbandingan 9 model (untuk tim teknis)"):
            st.dataframe(r["benchmark"].round(2), use_container_width=True, hide_index=True)

# ================= TELUSURI DATA =================
with st.expander("Telusuri data harian", expanded=False):
    f1, f2, f3 = st.columns([2, 2, 1])
    hari_pilih = f1.multiselect("Hari", URUTAN_HARI, placeholder="Semua hari")
    urut = f2.selectbox("Urutkan", ["Tanggal (lama ke baru)", "Penjualan tertinggi", "Penjualan terendah",
                                    "Pengunjung terbanyak", "Konversi tertinggi"])
    hanya_nol = f3.toggle("Hanya hari tanpa penjualan")

    tel = data.copy()
    if hari_pilih:
        tel = tel[tel["hari"].isin(hari_pilih)]
    if hanya_nol:
        tel = tel[tel["penjualan_idr"] == 0]
    tel["konversi"] = (tel["pesanan"] / tel["produk_diklik"].where(tel["produk_diklik"] > 0) * 100).round(1)
    kunci = {"Tanggal (lama ke baru)": ("tanggal", True), "Penjualan tertinggi": ("penjualan_idr", False),
             "Penjualan terendah": ("penjualan_idr", True), "Pengunjung terbanyak": ("pengunjung", False),
             "Konversi tertinggi": ("konversi", False)}[urut]
    tel = tel.sort_values(kunci[0], ascending=kunci[1])

    if tel.empty:
        catatan("Tidak ada hari yang cocok dengan pilihan ini.")
    else:
        catatan(f"{len(tel)} hari, total {rupiah(tel['penjualan_idr'].sum())} dari {tel['pesanan'].sum():.0f} pesanan.")
        st.dataframe(
            tel[["tanggal", "hari", "penjualan_idr", "pesanan", "aov_idr", "pengunjung", "produk_diklik", "konversi",
                 "pesanan_batal", "pembeli_baru", "pembeli_lama"]],
            hide_index=True, use_container_width=True,
            column_config={
                "tanggal": st.column_config.DateColumn("Tanggal", format="DD MMM YYYY"), "hari": "Hari",
                "penjualan_idr": st.column_config.NumberColumn("Penjualan (Rp)", format="localized"),
                "pesanan": st.column_config.NumberColumn("Pesanan"),
                "aov_idr": st.column_config.NumberColumn("Per pesanan (Rp)", format="localized"),
                "pengunjung": st.column_config.NumberColumn("Pengunjung"),
                "produk_diklik": st.column_config.NumberColumn("Klik"),
                "konversi": st.column_config.NumberColumn("Konversi (%)", format="%.1f"),
                "pesanan_batal": st.column_config.NumberColumn("Batal"),
                "pembeli_baru": st.column_config.NumberColumn("Pembeli baru"),
                "pembeli_lama": st.column_config.NumberColumn("Pelanggan lama"),
            })

        st.subheader("Detail satu hari")
        tgl = st.selectbox("Pilih tanggal", tel["tanggal"].dt.date.tolist(),
                           format_func=lambda d: f"{d:%d %b %Y} ({URUTAN_HARI[d.weekday()]})")
        tgl = pd.Timestamp(tgl)
        satu = daily[daily["tanggal"] == tgl].set_index("status_pesanan").reindex(list(NAMA_STATUS))
        d1, d2 = st.columns([3, 2])
        with d1:
            catatan("Per status pesanan")
            st.dataframe(
                satu.rename(index=NAMA_STATUS)[["penjualan_idr", "pesanan", "pesanan_batal", "pembeli"]],
                use_container_width=True,
                column_config={"penjualan_idr": st.column_config.NumberColumn("Penjualan (Rp)", format="localized"),
                               "pesanan": "Pesanan", "pesanan_batal": "Batal", "pembeli": "Pembeli"})
        with d2:
            catatan("Per sumber (pesanan dibuat)")
            sh = sumber[sumber["tanggal"] == tgl][["sumber", "penjualan_idr"]]
            st.dataframe(sh, hide_index=True, use_container_width=True,
                         column_config={"sumber": "Sumber",
                                        "penjualan_idr": st.column_config.NumberColumn("Penjualan (Rp)", format="localized")})
        rata = data["penjualan_idr"].mean()
        v = satu.loc["dibuat", "penjualan_idr"] if status == "dibuat" else satu.loc[status, "penjualan_idr"]
        if rata:
            catatan(f"Penjualan tanggal ini {rupiah(v)}, {abs(v - rata) / rata * 100:.0f}% "
                    f"{'di atas' if v >= rata else 'di bawah'} rata-rata harian periode ({rupiah(rata)}).")

    st.download_button("Unduh data periode ini (CSV)", data.to_csv(index=False).encode("utf-8"),
                       file_name=f"penjualan_{awal:%Y%m%d}_{akhir:%Y%m%d}.csv", mime="text/csv")

st.caption("Sumber: export Statistik Toko Shopee Seller Centre. Capstone A26-CS294.")
