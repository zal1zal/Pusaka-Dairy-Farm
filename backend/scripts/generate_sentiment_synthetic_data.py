"""Generate the synthetic sentiment dataset used while real labels are pending.

Clean labelled testimonials from the data team are not final yet, so this
set is a development placeholder only. It must never be reported as real
customer reviews. Templates deliberately share vocabulary across classes
(negations like "kirain amis, ternyata segar") so the classifier cannot
win by memorising one keyword per class. Each row keeps its template
family and a fold id, so the notebook and the IndoBERT run in Colab can
evaluate on identical group-aware folds.
"""

import csv
import random
from pathlib import Path

from sklearn.model_selection import StratifiedGroupKFold

OUTPUT = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "synthetic"
    / "sentiment_synthetic.csv"
)
ROWS_PER_CLASS = 150
SEED = 42

OPENERS = ["", "baru coba, ", "kemarin pesan, ", "sudah beberapa kali pesan, "]
ENDINGS = ["", ".", " sih.", " ya.", " banget."]

TEMPLATES: dict[str, list[str]] = {
    "positive": [
        "{s}rasanya creamy dan tidak amis sama sekali{e}",
        "{s}kirain bakal prengus, ternyata segar dan enak{e}",
        "{s}anak saya suka, biasanya susah minum susu{e}",
        "{s}pengirimannya cepat, kemasan rapi dan aman{e}",
        "{s}adminnya ramah, fast respon pas tanya-tanya{e}",
        "{s}sudah langganan, rasanya konsisten enak{e}",
        "{s}tidak enek, diminum pagi enak banget{e}",
        "{s}kemasannya bersih, susunya terasa segar{e}",
        "{s}awalnya ragu karena takut amis, ternyata tidak{e}",
        "{s}rasa susunya gurih, tidak terlalu manis{e}",
        "{s}ibu saya cocok, katanya badan terasa lebih enak{e}",
        "{s}harga segini kualitasnya oke, tidak mengecewakan{e}",
        "{s}datang masih dingin, segar pas diminum{e}",
        "{s}tidak ada bau prengus seperti yang saya takutkan{e}",
        "{s}anak minta dibuatkan lagi, doyan banget{e}",
        "{s}pelayanannya bagus, dikirim sesuai jadwal{e}",
        "{s}teksturnya lembut, enak diminum hangat{e}",
        "{s}sudah repeat order tiga kali, puas{e}",
        "{s}rasanya mirip susu segar, tidak ada rasa aneh{e}",
        "{s}kemasan tidak bocor, sampai rumah aman{e}",
        "{s}suami yang awalnya tidak suka susu kambing jadi ikut minum{e}",
        "{s}enak dicampur madu, anak-anak suka{e}",
        "{s}admin fast respon, pengiriman juga cepat{e}",
        "{s}tidak bikin perut kembung seperti susu sapi{e}",
        "{s}kualitasnya bagus, terasa beda dari yang di pasaran{e}",
        "{s}segar, tidak asam, rasanya pas{e}",
        "{s}recommended buat yang baru mau coba susu kambing{e}",
        "{s}rasanya ringan, tidak enek sama sekali{e}",
        "{s}pengemasan rapi pakai ice gel, tetap segar{e}",
        "{s}puas banget, bakal pesan lagi minggu depan{e}",
    ],
    "neutral": [
        "{s}rasanya biasa saja, standar susu kambing{e}",
        "{s}kemasan oke, rasa tidak istimewa{e}",
        "{s}pengiriman sesuai estimasi, tidak cepat tidak lambat{e}",
        "{s}baru sekali coba, belum terasa bedanya{e}",
        "{s}rasanya lumayan, tapi tidak sampai bikin nagih{e}",
        "{s}admin balasnya standar, cukup membantu{e}",
        "{s}anak mau minum tapi tidak terlalu antusias{e}",
        "{s}ada sedikit rasa amis tapi masih wajar{e}",
        "{s}kualitasnya sebanding dengan harganya{e}",
        "{s}belum bisa menilai, baru minum dua kali{e}",
        "{s}rasanya mirip susu kambing pada umumnya{e}",
        "{s}kemasan sederhana, isinya sesuai deskripsi{e}",
        "{s}tidak enak banget, tidak jelek juga{e}",
        "{s}pengiriman agak lama tapi masih dalam estimasi{e}",
        "{s}rasa gurihnya terasa, tapi agak enek sedikit{e}",
        "{s}biasa saja, mungkin perlu coba lagi{e}",
        "{s}tidak ada keluhan, tapi juga tidak ada yang spesial{e}",
        "{s}susu sampai dalam keadaan baik, rasa standar{e}",
        "{s}anak saya minum setengah, sisanya tidak habis{e}",
        "{s}harganya wajar untuk ukuran segini{e}",
        "{s}rasanya oke, cuma aromanya agak kuat{e}",
        "{s}admin ramah tapi balasnya agak lama{e}",
        "{s}belum terasa efek apa-apa, masih observasi{e}",
        "{s}kemasan rapi, rasa susu kambing biasa{e}",
        "{s}tidak amis parah, tapi tetap terasa khas kambingnya{e}",
        "{s}cukup puas, walau ekspektasi saya lebih tinggi{e}",
        "{s}rasanya tidak berubah dari pembelian sebelumnya{e}",
        "{s}lumayan buat selingan, bukan yang terbaik{e}",
        "{s}pengiriman oke, produk sesuai pesanan{e}",
        "{s}masih ragu mau langganan atau tidak{e}",
    ],
    "negative": [
        "{s}rasanya amis banget, anak saya tidak mau minum{e}",
        "{s}susunya asam, sepertinya sudah basi pas sampai{e}",
        "{s}kemasan bocor, isinya tumpah di kardus{e}",
        "{s}pengiriman lama banget, sampai rumah sudah tidak dingin{e}",
        "{s}admin slow respon, ditanya tidak dibalas-balas{e}",
        "{s}bau prengusnya kuat, enek pas diminum{e}",
        "{s}perut saya mules setelah minum ini{e}",
        "{s}rasanya kecut, beda jauh dari pembelian sebelumnya{e}",
        "{s}botolnya pecah di jalan, kecewa banget{e}",
        "{s}harga segini kualitasnya mengecewakan{e}",
        "{s}anak muntah karena rasanya terlalu amis{e}",
        "{s}sudah komplain tapi tidak ada tindak lanjut{e}",
        "{s}susunya menggumpal, sepertinya tidak segar{e}",
        "{s}pengiriman telat dua hari tanpa kabar{e}",
        "{s}rasanya hambar dan amis, tidak enak sama sekali{e}",
        "{s}kemasan penyok dan segelnya rusak{e}",
        "{s}baru dibuka sudah bau asam menyengat{e}",
        "{s}tidak sesuai deskripsi, isinya kurang{e}",
        "{s}suami diare setelah minum semalam{e}",
        "{s}pelayanannya buruk, admin judes pas ditanya{e}",
        "{s}rasa susunya aneh, seperti sudah basi{e}",
        "{s}datang dalam keadaan hangat, ice gel sudah cair semua{e}",
        "{s}kecewa, biasanya enak kali ini amis banget{e}",
        "{s}anak kapok, tidak mau susu kambing lagi{e}",
        "{s}kemasan bocor lagi, sudah dua kali kejadian{e}",
        "{s}rasanya terlalu enek, tidak bisa dihabiskan{e}",
        "{s}orderan salah kirim dan lama diganti{e}",
        "{s}bau prengusnya nempel, gelas saja masih bau{e}",
        "{s}kualitas menurun, tidak segar seperti dulu{e}",
        "{s}tidak recommended, pengiriman dan rasa sama-sama buruk{e}",
    ],
}


# Short clauses shared across template families, the way real reviews
# repeat the same sentiment words. Without them every family would own a
# private vocabulary and group-aware folds would measure template novelty
# instead of sentiment. Negations appear on both sides on purpose.
CLAUSES: dict[str, list[str]] = {
    "positive": [
        "rasanya enak",
        "tidak amis",
        "segar banget",
        "anak suka",
        "bakal pesan lagi",
        "pengiriman cepat",
        "admin ramah",
        "kemasan rapi",
        "tidak mengecewakan",
        "recommended",
    ],
    "neutral": [
        "biasa saja",
        "standar saja",
        "lumayan",
        "belum terasa bedanya",
        "tidak istimewa",
        "cukup oke",
        "masih wajar",
        "belum bisa menilai",
    ],
    "negative": [
        "kecewa banget",
        "amis banget",
        "tidak enak",
        "pengiriman lama",
        "admin slow respon",
        "kemasan rusak",
        "tidak recommended",
        "kapok pesan lagi",
    ],
}


def build_rows() -> list[dict[str, str]]:
    rng = random.Random(SEED)
    rows: list[dict[str, str]] = []
    for label, templates in TEMPLATES.items():
        seen: set[str] = set()
        combos = [
            (index, opener, ending, clause)
            for index in range(len(templates))
            for opener in OPENERS
            for ending in ENDINGS
            for clause in [""] + CLAUSES[label]
        ]
        rng.shuffle(combos)
        for index, opener, ending, clause in combos:
            if len(seen) >= ROWS_PER_CLASS:
                break
            text = templates[index].format(s=opener, e="").strip()
            if clause:
                text = f"{text}, {clause}"
            text = f"{text}{ending}".strip()
            text = text[0].upper() + text[1:]
            if text in seen:
                continue
            seen.add(text)
            rows.append(
                {
                    "text": text,
                    "label": label,
                    "template_family": f"{label}-{index:02d}",
                    "source": "synthetic_template",
                }
            )
    rng.shuffle(rows)
    # Identical folds for every model compared on this data, IndoBERT
    # included, so the comparison stays methodologically fair.
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    labels = [row["label"] for row in rows]
    groups = [row["template_family"] for row in rows]
    for fold_id, (_, test_idx) in enumerate(
        splitter.split(rows, labels, groups)
    ):
        for idx in test_idx:
            rows[idx]["fold_id"] = str(fold_id)
    return rows


def main() -> None:
    rows = build_rows()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["text", "label", "template_family", "fold_id", "source"],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
