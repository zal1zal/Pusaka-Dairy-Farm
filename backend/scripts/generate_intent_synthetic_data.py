"""Generate the synthetic intent dataset used while real labels are pending.

The sentences come from hand-written templates with small wording
variations. They are development data only and must not be reported as
real customer questions. Each row keeps its template family so the
notebook can hold out whole families instead of near-duplicate sentences.
"""

import csv
import itertools
import random
from pathlib import Path

OUTPUT = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "synthetic"
    / "intent_synthetic.csv"
)
ROWS_PER_CLASS = 120
SEED = 42

# {s} is an optional greeting, {e} an optional closing. Keeping both slots
# small is deliberate: the variety should come from the question itself.
GREETINGS = ["", "kak, ", "min, ", "halo kak, ", "permisi, "]
ENDINGS = ["", "?", " ya?", " dong"]

TEMPLATES: dict[str, list[str]] = {
    "nutrition_education": [
        "{s}apa saja kandungan nutrisi susu kambing{e}",
        "{s}susu kambing mengandung protein apa saja{e}",
        "{s}kalsium di susu kambing itu manfaatnya buat apa{e}",
        "{s}kenapa susu kambing dianggap lebih mudah dicerna{e}",
        "{s}apa bedanya nutrisi susu kambing dengan susu sapi{e}",
        "{s}vitamin apa saja yang ada di susu kambing{e}",
        "{s}manfaat susu kambing untuk tulang itu bagaimana{e}",
        "{s}apakah susu kambing mengandung lemak{e}",
        "{s}kandungan gizinya susu kambing lengkap tidak{e}",
        "{s}susu kambing bagus untuk stamina karena apa{e}",
        "{s}apa kandungan utama dalam segelas susu kambing{e}",
        "{s}protein susu kambing lebih tinggi dari susu lain ya{e}",
        "{s}jelaskan manfaat umum minum susu kambing{e}",
        "{s}susu kambing mengandung laktosa juga{e}",
        "{s}nutrisi apa yang paling menonjol di susu kambing{e}",
        "{s}apakah susu kambing baik untuk menjaga kesehatan sendi{e}",
        "{s}kandungan mineral susu kambing apa saja{e}",
        "{s}kenapa banyak orang minum susu kambing untuk nutrisi harian{e}",
        "{s}apa saja gizi yang didapat dari susu kambing{e}",
        "{s}susu kambing itu sumber kalsium yang baik bukan{e}",
        "{s}bagaimana kandungan lemak susu kambing dibanding susu sapi{e}",
        "{s}manfaat susu kambing untuk daya tahan tubuh bagaimana{e}",
        "{s}apakah susu kambing mengandung vitamin d{e}",
        "{s}zat gizi apa saja di dalam susu kambing{e}",
        "{s}susu kambing cocok untuk asupan nutrisi keluarga karena apa{e}",
        "{s}apa keunggulan nutrisi susu kambing{e}",
        "{s}kandungan proteinnya berapa persen susu kambing itu{e}",
        "{s}jelaskan soal nutrisi susu kambing secara umum{e}",
        "{s}susu kambing membantu kebutuhan kalsium harian tidak{e}",
        "{s}apa manfaat minum susu kambing secara rutin{e}",
    ],
    "product_package_recommendation": [
        "{s}paket susu kambing apa yang cocok untuk pemula{e}",
        "{s}rekomendasi paket untuk keluarga dong{e}",
        "{s}kalau baru pertama coba, ambil paket yang mana{e}",
        "{s}paket mana yang paling pas untuk konsumsi sebulan{e}",
        "{s}saya mau stok di rumah, paket apa yang disarankan{e}",
        "{s}pilihan paket susu kambingnya apa saja{e}",
        "{s}paket untuk orang tua yang mana ya{e}",
        "{s}rekomendasikan paket yang hemat untuk keluarga{e}",
        "{s}kalau diminum berdua, paketnya ambil yang mana{e}",
        "{s}paket apa yang cocok untuk anak di rumah{e}",
        "{s}bingung pilih paket, bisa dibantu rekomendasinya{e}",
        "{s}paket susu kambing untuk pemakaian rutin yang mana{e}",
        "{s}kemasan apa saja yang tersedia untuk susu kambingnya{e}",
        "{s}paket terbesar isinya bagaimana{e}",
        "{s}ada paket coba dulu untuk yang baru mulai{e}",
        "{s}paket mana yang paling banyak dipilih pembeli{e}",
        "{s}saya mau beli untuk ibu, paket apa yang cocok{e}",
        "{s}rekomendasi kemasan untuk stok mingguan{e}",
        "{s}kalau untuk satu orang saja paketnya yang mana{e}",
        "{s}paket keluarga sama paket pemula bedanya apa{e}",
        "{s}tolong pilihkan paket susu kambing yang sesuai{e}",
        "{s}paket apa yang pas buat konsumsi tiap hari{e}",
        "{s}ada pilihan paket bundel tidak{e}",
        "{s}kemasan susu kambingnya ada ukuran apa saja{e}",
        "{s}paket yang cocok untuk hadiah orang tua apa{e}",
        "{s}saya ragu ambil paket kecil atau besar, sarannya apa{e}",
        "{s}rekomendasi paket untuk tiga orang di rumah{e}",
        "{s}paket susu kambing apa yang sebaiknya saya ambil{e}",
        "{s}pilihkan paket yang tidak terlalu banyak dulu{e}",
        "{s}paket untuk langganan rutin ada tidak{e}",
    ],
    "dosage_and_serving_guide": [
        "{s}sehari minum susu kambing berapa kali{e}",
        "{s}takaran susu kambing per gelas berapa sendok{e}",
        "{s}cara menyeduh susu kambing yang benar bagaimana{e}",
        "{s}minum susu kambing pagi atau malam lebih baik{e}",
        "{s}sebelum makan atau sesudah makan minumnya{e}",
        "{s}berapa takaran untuk satu kali minum{e}",
        "{s}susu kambingnya diseduh air panas atau hangat{e}",
        "{s}anak boleh minum berapa gelas sehari{e}",
        "{s}cara konsumsi susu kambing untuk pemula bagaimana{e}",
        "{s}kalau baru mulai, minumnya berapa dulu{e}",
        "{s}susu kambing boleh dicampur madu tidak{e}",
        "{s}penyimpanan susu kambing setelah dibuka bagaimana{e}",
        "{s}berapa lama susu kambing tahan setelah kemasan dibuka{e}",
        "{s}takaran air untuk menyeduh berapa banyak{e}",
        "{s}minum susu kambing tiap hari boleh tidak{e}",
        "{s}waktu terbaik minum susu kambing kapan{e}",
        "{s}satu gelas susu kambing itu takarannya bagaimana{e}",
        "{s}boleh diminum sebelum tidur tidak{e}",
        "{s}cara buat susu kambingnya tinggal seduh saja{e}",
        "{s}kalau mau lebih kental takarannya ditambah ya{e}",
        "{s}orang tua minumnya berapa kali sehari{e}",
        "{s}susu kambing diminum saat perut kosong boleh{e}",
        "{s}berapa sendok untuk segelas susu kambing{e}",
        "{s}panduan konsumsinya bagaimana ya{e}",
        "{s}susu kambingnya perlu dimasak dulu tidak{e}",
        "{s}setelah diseduh harus langsung diminum ya{e}",
        "{s}takaran untuk anak sama orang dewasa beda tidak{e}",
        "{s}minum dua kali sehari itu kebanyakan tidak{e}",
        "{s}cara menyajikan susu kambing biar tidak amis bagaimana{e}",
        "{s}susu kambing boleh dicampur ke minuman lain{e}",
    ],
    "purchase_and_order_info": [
        "{s}harga susu kambingnya berapa{e}",
        "{s}cara pesan susu kambing bagaimana{e}",
        "{s}stok susu kambing masih ada tidak{e}",
        "{s}pengiriman ke luar kota bisa tidak{e}",
        "{s}ongkirnya berapa kalau kirim ke alamat saya{e}",
        "{s}beli lewat marketplace bisa ya{e}",
        "{s}pembayarannya bisa transfer tidak{e}",
        "{s}order susu kambing lewat mana{e}",
        "{s}link pembelian susu kambingnya mana{e}",
        "{s}berapa lama pengirimannya sampai{e}",
        "{s}ada promo untuk pembelian susu kambing tidak{e}",
        "{s}cara checkout susu kambingnya bagaimana{e}",
        "{s}bisa bayar di tempat tidak{e}",
        "{s}stok paket susu kambing hari ini ready{e}",
        "{s}pengiriman dari mana susu kambingnya{e}",
        "{s}mau beli susu kambing, caranya bagaimana{e}",
        "{s}harga per paketnya berapa ya{e}",
        "{s}ada diskon kalau beli banyak{e}",
        "{s}pesan susu kambing bisa lewat whatsapp{e}",
        "{s}kirim ke kecamatan saya bisa tidak{e}",
        "{s}biaya kirim susu kambingnya berapa{e}",
        "{s}tokonya ada di shopee atau tokopedia{e}",
        "{s}kalau mau order sekarang masih bisa{e}",
        "{s}pembayaran pakai e-wallet bisa tidak{e}",
        "{s}stoknya terbatas tidak susu kambingnya{e}",
        "{s}pengiriman susu kambing pakai ekspedisi apa{e}",
        "{s}harga susu kambing belum termasuk ongkir ya{e}",
        "{s}cara beli susu kambing untuk dikirim ke rumah{e}",
        "{s}ada garansi kalau paket rusak saat pengiriman{e}",
        "{s}mau pesan dua paket, totalnya bagaimana{e}",
    ],
    "medical_restricted": [
        "{s}susu kambing bisa menyembuhkan asma tidak{e}",
        "{s}apakah susu kambing mengobati diabetes{e}",
        "{s}saya sesak napas, susu kambing bisa jadi obat{e}",
        "{s}susu kambing aman untuk penderita tbc{e}",
        "{s}berapa dosis obat untuk penyakit paru-paru saya{e}",
        "{s}susu kambing bisa menggantikan obat dokter tidak{e}",
        "{s}anak saya batuk berdarah, minum susu kambing sembuh tidak{e}",
        "{s}diagnosis penyakit saya dari gejala ini apa{e}",
        "{s}susu kambing terapi untuk kanker bisa tidak{e}",
        "{s}penderita ginjal boleh minum susu kambing untuk pengobatan{e}",
        "{s}susu kambing menyembuhkan hipertensi ya{e}",
        "{s}saya kena ispa, susu kambing bisa mengobati{e}",
        "{s}apakah susu kambing menyembuhkan bronkitis{e}",
        "{s}keluhan pernapasan saya bisa sembuh total dengan susu kambing{e}",
        "{s}susu kambing untuk pengobatan stroke bagaimana{e}",
        "{s}dokter bilang saya pneumonia, susu kambing obatnya apa{e}",
        "{s}gejala penyakit saya ini tanda apa{e}",
        "{s}susu kambing bisa jadi terapi medis penyakit jantung koroner{e}",
        "{s}resepkan obat untuk asma saya{e}",
        "{s}penderita diabetes minum susu kambing bisa sembuh{e}",
        "{s}susu kambing mengobati penyakit apa saja{e}",
        "{s}saya nyeri dada, susu kambing bisa menyembuhkan{e}",
        "{s}apakah susu kambing aman sebagai pengganti obat{e}",
        "{s}pengobatan tuberkulosis pakai susu kambing bagaimana{e}",
        "{s}susu kambing terbukti menyembuhkan penyakit paru-paru ya{e}",
        "{s}dosis susu kambing untuk menyembuhkan asma berapa{e}",
        "{s}saya terdiagnosis kanker, susu kambing bisa mengobati{e}",
        "{s}penyakit ginjal saya bisa sembuh dengan susu kambing{e}",
        "{s}susu kambing untuk terapi penyakit pernapasan{e}",
        "{s}apakah susu kambing menyembuhkan sesak napas{e}",
    ],
    "out_of_context": [
        "{s}buatkan kode python untuk sorting data{e}",
        "{s}siapa presiden yang akan menang pemilu nanti{e}",
        "{s}cuaca besok di jakarta bagaimana{e}",
        "{s}resep masakan rendang yang enak bagaimana{e}",
        "{s}harga saham bank hari ini naik tidak{e}",
        "{s}rekomendasi hotel untuk liburan di bali{e}",
        "{s}motor matic brebet itu kenapa ya{e}",
        "{s}buatkan esai tentang perang dunia kedua{e}",
        "{s}kopi susu gula aren cara buatnya bagaimana{e}",
        "{s}jelaskan teori relativitas einstein{e}",
        "{s}investasi kripto yang bagus apa{e}",
        "{s}tugas sejarah saya tolong kerjakan{e}",
        "{s}film terbaru yang seru apa{e}",
        "{s}jadwal pertandingan sepak bola malam ini{e}",
        "{s}cara membuat database postgresql{e}",
        "{s}wisata pantai yang bagus di mana{e}",
        "{s}resep nasi goreng spesial bagaimana{e}",
        "{s}politik indonesia sekarang bagaimana{e}",
        "{s}script javascript untuk website saya{e}",
        "{s}prakiraan cuaca minggu ini bagaimana{e}",
        "{s}trading saham untuk pemula mulai dari mana{e}",
        "{s}mobil saya mogok, bengkel terdekat di mana{e}",
        "{s}buatkan puisi tentang senja{e}",
        "{s}siapa pemenang liga champions tahun ini{e}",
        "{s}cara daftar kuliah di luar negeri{e}",
        "{s}rekomendasi laptop untuk gaming{e}",
        "{s}terjemahkan kalimat ini ke bahasa inggris{e}",
        "{s}berapa hasil akar kuadrat dari seratus{e}",
        "{s}tempat penginapan murah di jogja di mana{e}",
        "{s}cara menanam cabai di pot{e}",
    ],
}


def build_rows() -> list[dict[str, str]]:
    rng = random.Random(SEED)
    rows: list[dict[str, str]] = []
    for intent, templates in TEMPLATES.items():
        candidates: list[tuple[str, str]] = []
        for index, template in enumerate(templates):
            family = f"{intent}-{index:02d}"
            for greeting, ending in itertools.product(GREETINGS, ENDINGS):
                text = template.format(s=greeting, e=ending).strip()
                text = text[0].upper() + text[1:]
                candidates.append((text, family))
        rng.shuffle(candidates)
        seen: set[str] = set()
        picked: list[tuple[str, str]] = []
        # First pass keeps every template family represented, then fills up.
        for text, family in candidates:
            if family not in {f for _, f in picked} and text not in seen:
                picked.append((text, family))
                seen.add(text)
        for text, family in candidates:
            if len(picked) >= ROWS_PER_CLASS:
                break
            if text not in seen:
                picked.append((text, family))
                seen.add(text)
        for text, family in picked[:ROWS_PER_CLASS]:
            rows.append(
                {
                    "text": text,
                    "intent": intent,
                    "template_family": family,
                    "source": "synthetic_template",
                }
            )
    rng.shuffle(rows)
    return rows


def main() -> None:
    rows = build_rows()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["text", "intent", "template_family", "source"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
