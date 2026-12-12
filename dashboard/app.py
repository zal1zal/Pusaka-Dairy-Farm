"""Dashboard Penjualan Shopee — Pusaka Dairy Farm
Jalankan: python -m streamlit run app.py
Input: pusaka_shopee_clean.xlsx (output notebook 01, sheet `daily` dan `sumber`)
"""
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Dashboard Penjualan · Pusaka Dairy Farm", page_icon="🐐", layout="wide")

HIJAU, ORANYE, ABU = "#3DBE8B", "#F2A541", "#8A8F98"
URUTAN_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_STATUS = {"dibuat": "Pesanan Dibuat", "siap_dikirim": "Siap Dikirim", "dibayar": "Dibayar"}


def rupiah(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def rapikan(fig, tinggi=320):
    """Tampilan grafik seragam: latar transparan, tanpa judul ganda, margin kecil."""
    fig.update_layout(height=tinggi, margin=dict(l=10, r=10, t=10, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.2), hovermode="x unified")
    return fig


def persen_ubah(baru, lama):
    return None if not lama else f"{(baru - lama) / lama * 100:+.0f}%"


@st.cache_data
def baca_data(file):
    daily = pd.read_excel(file, sheet_name="daily")
    sumber = pd.read_excel(file, sheet_name="sumber")
    daily["tanggal"] = pd.to_datetime(daily["tanggal"])
    sumber["tanggal"] = pd.to_datetime(sumber["tanggal"])
    return daily, sumber


# ================= SIDEBAR =================
st.sidebar.title("🐐 Pusaka Dairy Farm")
st.sidebar.caption("Dashboard penjualan Shopee untuk pemilik usaha")

file = st.sidebar.file_uploader("1️⃣ Upload data (.xlsx)", type="xlsx",
                                help="File hasil cleaning: pusaka_shopee_clean.xlsx")
if file is None:
    st.title("Dashboard Penjualan Shopee")
    st.info("👈 Mulai dengan upload file **pusaka_shopee_clean.xlsx** di panel kiri.")
    st.markdown("**Yang akan kamu lihat:** ringkasan penjualan, tren harian, hari paling ramai, "
                "di mana calon pembeli berhenti, dan dari mana penjualan datang.")
    st.stop()

try:
    daily, sumber = baca_data(file)
except ImportError as e:
    st.error(f"Ada library yang belum terpasang atau versinya terlalu lama.\n\nDetail: {e}")
    st.stop()
except ValueError as e:
    st.error(f"Sheet **daily** atau **sumber** tidak ditemukan. Pastikan file adalah hasil notebook 01.\n\nDetail: {e}")
    st.stop()
except Exception as e:
    st.error(f"File tidak bisa dibaca.\n\nDetail: {e}")
    st.stop()

tgl_min, tgl_max = daily["tanggal"].min().date(), daily["tanggal"].max().date()
rentang = st.sidebar.date_input("2️⃣ Pilih periode", value=(tgl_min, tgl_max), min_value=tgl_min, max_value=tgl_max)
if len(rentang) != 2:
    st.warning("Pilih tanggal awal **dan** tanggal akhir di kalender.")
    st.stop()
awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])

status = st.sidebar.radio("3️⃣ Status pesanan", list(NAMA_STATUS), format_func=NAMA_STATUS.get,
                          help="Dibuat = pesanan masuk. Siap Dikirim = sudah diproses. Dibayar = uang sudah diterima.")

with st.sidebar.expander("📖 Arti istilah"):
    st.markdown("""
- **Pengunjung**: orang yang membuka toko pada hari itu.
- **Produk diklik**: berapa kali halaman produk dibuka.
- **Konversi**: dari 100 klik produk, berapa yang jadi pesanan.
- **Rata-rata per pesanan**: nilai belanja rata-rata satu pesanan.
""")

data = daily[(daily["status_pesanan"] == status) & daily["tanggal"].between(awal, akhir)].sort_values("tanggal")
if data.empty:
    st.warning("Tidak ada data pada periode ini. Coba perlebar periode.")
    st.stop()

# ================= HEADER & KPI =================
st.title("Dashboard Penjualan Shopee")
st.caption(f"📅 {awal:%d %b %Y} – {akhir:%d %b %Y} · {len(data)} hari · {NAMA_STATUS[status]}")

# Bandingkan paruh kedua periode dengan paruh pertama (untuk panah naik/turun)
tengah = len(data) // 2
p1, p2 = data.iloc[:tengah], data.iloc[tengah:]

total_jual, total_pesanan, total_klik = data["penjualan_idr"].sum(), data["pesanan"].sum(), data["produk_diklik"].sum()
aov = total_jual / total_pesanan if total_pesanan else 0
konversi = total_pesanan / total_klik * 100 if total_klik else 0

with st.container(border=True):
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("💰 Total Penjualan", rupiah(total_jual),
              persen_ubah(p2["penjualan_idr"].mean(), p1["penjualan_idr"].mean()),
              help="Panah = rata-rata harian paruh kedua periode dibanding paruh pertama")
    k2.metric("📦 Total Pesanan", f"{total_pesanan:.0f}",
              persen_ubah(p2["pesanan"].mean(), p1["pesanan"].mean()))
    k3.metric("🧾 Rata-rata per Pesanan", rupiah(aov))
    k4.metric("🎯 Konversi", f"{konversi:.1f}%", help="Pesanan dibagi produk diklik (definisi Shopee)")
    st.caption(f"Rata-rata **{rupiah(data['penjualan_idr'].mean())}/hari** dari "
               f"**{data['pesanan'].mean():.1f} pesanan/hari**. Panah hijau/merah: paruh kedua periode vs paruh pertama.")

# ================= RINGKASAN OTOMATIS =================
pola = data.groupby("hari")[["penjualan_idr", "pesanan", "pengunjung"]].mean().reindex(URUTAN_HARI)
hari_terbaik = pola["penjualan_idr"].idxmax()
wk = data.groupby("is_weekend")[["pesanan", "pengunjung"]].mean()
pb_lama = data["pembeli_lama"].sum() / max(data["pembeli_baru"].sum() + data["pembeli_lama"].sum(), 1) * 100

poin = [f"📅 Hari paling laris: **{hari_terbaik}** (rata-rata {rupiah(pola.loc[hari_terbaik, 'penjualan_idr'])})."]
if len(wk) == 2:
    poin.append(f"🛋️ Weekend lebih ramai pengunjung ({wk.loc[True, 'pengunjung']:.0f} vs {wk.loc[False, 'pengunjung']:.0f}/hari), "
                f"tetapi pesanannya {'lebih sedikit' if wk.loc[True, 'pesanan'] < wk.loc[False, 'pesanan'] else 'lebih banyak'} "
                f"({wk.loc[True, 'pesanan']:.1f} vs {wk.loc[False, 'pesanan']:.1f}/hari).")
poin.append(f"🎯 Dari setiap **100 klik produk**, sekitar **{konversi:.0f}** menjadi pesanan.")
poin.append(f"🤝 **{pb_lama:.0f}%** pembeli adalah pelanggan lama.")

with st.container(border=True):
    st.subheader("💡 Ringkasan")
    st.markdown("\n".join(f"- {p}" for p in poin))

# ================= TABS =================
tab1, tab2, tab3, tab4 = st.tabs(["📈 Tren Harian", "📅 Pola Hari", "🔻 Perjalanan Pembeli", "🛒 Sumber & Pembeli"])

with tab1:
    with st.container(border=True):
        metrik = st.segmented_control("Tampilkan", ["Penjualan", "Pesanan", "Pengunjung"], default="Penjualan")
        metrik = metrik or "Penjualan"
        kolom = {"Penjualan": "penjualan_idr", "Pesanan": "pesanan", "Pengunjung": "pengunjung"}[metrik]

        tren = data[["tanggal", kolom]].copy()
        tren["Rata-rata 7 hari"] = tren[kolom].rolling(7, min_periods=1).mean()
        fig = px.bar(tren, x="tanggal", y=kolom, labels={"tanggal": "", kolom: metrik},
                     color_discrete_sequence=[HIJAU], opacity=0.55)
        fig.add_scatter(x=tren["tanggal"], y=tren["Rata-rata 7 hari"], mode="lines",
                        name="Rata-rata 7 hari", line=dict(color=ORANYE, width=3))
        st.plotly_chart(rapikan(fig, 360), use_container_width=True)
        st.caption("Batang = angka per hari. Garis oranye = rata-rata 7 hari, untuk melihat arah tren tanpa terganggu naik-turun harian.")

    terbaik = data.loc[data["penjualan_idr"].idxmax()]
    nol = data[data["penjualan_idr"] == 0]
    c1, c2 = st.columns(2)
    c1.success(f"🏆 Hari terbaik: **{terbaik['tanggal']:%d %b} ({terbaik['hari']})**, "
               f"{rupiah(terbaik['penjualan_idr'])} dari {terbaik['pesanan']:.0f} pesanan.")
    if len(nol):
        c2.warning(f"⚠️ {len(nol)} hari tanpa penjualan: {', '.join(nol['tanggal'].dt.strftime('%d %b'))}.")

with tab2:
    with st.container(border=True):
        st.markdown("**Rata-rata per hari dalam seminggu**")
        pilih = st.segmented_control("Ukuran", ["Penjualan", "Pesanan", "Pengunjung"], default="Penjualan", key="pola")
        pilih = pilih or "Penjualan"
        kol = {"Penjualan": "penjualan_idr", "Pesanan": "pesanan", "Pengunjung": "pengunjung"}[pilih]
        pp = pola.reset_index()
        pp["warna"] = ["Tertinggi" if v == pp[kol].max() else "Lainnya" for v in pp[kol]]
        fig = px.bar(pp, x="hari", y=kol, color="warna", labels={"hari": "", kol: pilih, "warna": ""},
                     color_discrete_map={"Tertinggi": HIJAU, "Lainnya": ABU})
        st.plotly_chart(rapikan(fig), use_container_width=True)
        st.caption(f"Setiap hari hanya punya ±{len(data) // 7} data, jadi pola ini masih perkiraan awal.")

with tab3:
    with st.container(border=True):
        st.markdown("**Dari pengunjung sampai pembayaran**")
        semua = daily[daily["tanggal"].between(awal, akhir)]
        dibuat = semua[semua["status_pesanan"] == "dibuat"]
        per_status = semua.groupby("status_pesanan")["pesanan"].sum()
        funnel = pd.DataFrame({
            "tahap": ["Pengunjung", "Produk diklik", "Pesanan dibuat", "Siap dikirim", "Dibayar"],
            "jumlah": [dibuat["pengunjung"].sum(), dibuat["produk_diklik"].sum(),
                       per_status.get("dibuat", 0), per_status.get("siap_dikirim", 0), per_status.get("dibayar", 0)],
        })
        fig = px.funnel(funnel, x="jumlah", y="tahap", color_discrete_sequence=[HIJAU])
        st.plotly_chart(rapikan(fig), use_container_width=True)

        klik, buat, bayar = funnel["jumlah"][1], funnel["jumlah"][2], funnel["jumlah"][4]
        a, b = st.columns(2)
        a.metric("Klik → Pesanan", f"{buat / klik * 100:.0f}%" if klik else "-", help="Tahap dengan penurunan terbesar")
        b.metric("Pesanan → Dibayar", f"{bayar / buat * 100:.0f}%" if buat else "-")
        st.info("👉 Penurunan terbesar biasanya terjadi dari **klik ke pesanan**: calon pembeli sudah tertarik, "
                "tetapi belum yakin. Edukasi produk dan chatbot bertujuan menjawab keraguan di tahap ini.")

with tab4:
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.markdown("**Dari mana penjualan datang?**")
        s = sumber[sumber["tanggal"].between(awal, akhir)].groupby("sumber")["penjualan_idr"].sum()
        s = s[s > 0].sort_values().reset_index()
        s["persen"] = (s["penjualan_idr"] / s["penjualan_idr"].sum() * 100).round(1).astype(str) + "%"
        fig = px.bar(s, x="penjualan_idr", y="sumber", orientation="h", text="persen",
                     labels={"penjualan_idr": "Rp", "sumber": ""}, color_discrete_sequence=[HIJAU])
        st.plotly_chart(rapikan(fig, 260), use_container_width=True)
        st.caption("Sumber tanpa penjualan (Live, Video, Iklan Shopee) tidak ditampilkan.")

    with c2.container(border=True):
        st.markdown("**Pembeli baru vs pelanggan lama**")
        pb = pd.DataFrame({"jenis": ["Pembeli baru", "Pelanggan lama"],
                           "jumlah": [data["pembeli_baru"].sum(), data["pembeli_lama"].sum()]})
        fig = px.pie(pb, names="jenis", values="jumlah", hole=0.6, color_discrete_sequence=[ORANYE, HIJAU])
        st.plotly_chart(rapikan(fig, 260), use_container_width=True)
        st.caption("Dihitung per hari, jadi pelanggan yang membeli di hari berbeda bisa terhitung lebih dari sekali.")

with st.expander("📋 Lihat & unduh data"):
    st.dataframe(data, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Unduh data (CSV)", data.to_csv(index=False).encode("utf-8"),
                       file_name=f"penjualan_{awal:%Y%m%d}_{akhir:%Y%m%d}.csv", mime="text/csv")

st.caption("Sumber: export Statistik Toko Shopee Seller Centre · Capstone A26-CS294")
