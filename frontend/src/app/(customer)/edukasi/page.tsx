import Image from "next/image";
import Link from "next/link";

export const metadata = {
  title: "Mengenal susu kambing",
  description: "Kenali pemerahan, pasteurisasi, pembekuan dan cara menyajikan susu kambing di rumah.",
};

const chapters = [
  {
    id: "pemerahan",
    photo: "milking",
    title: "Pemerahan",
    body: "Kebersihan tangan, ambing, dan wadah sangat penting saat pemerahan. Setelah diperah, susu perlu segera didinginkan agar bakteri tidak cepat berkembang.",
  },
  {
    id: "pasteurisasi",
    photo: "handling",
    title: "Pasteurisasi dan pembekuan",
    body: "Pasteurisasi memanaskan susu pada suhu dan waktu tertentu untuk mengurangi mikroba berbahaya. Pembekuan membantu memperpanjang masa simpan, tetapi tidak menggantikan pasteurisasi. Periksa keterangan pada label sebelum minum.",
  },
  {
    id: "penyajian",
    photo: "pour",
    title: "Penyajian di rumah",
    body: "Cairkan susu beku di bagian pendingin kulkas, bukan di meja dapur. Tuang ke gelas bersih dan ikuti petunjuk pada kemasan untuk batas konsumsi setelah dibuka.",
  },
];

export default function Education() {
  return <article className="essay">
    <div className="wrap">
      <h1>Dari peternakan ke rumah</h1>
      <p>Bagaimana susu kambing ditangani setelah diperah? Kenali prosesnya sebelum Anda menyajikannya di rumah.</p>
    </div>
    {chapters.map(({ id, photo, title, body }) => (
      <section key={id}>
        <div className="wrap">
          <Image src={`/assets/story/${photo}.webp`} alt="" width={1200} height={900}
            sizes="(max-width: 800px) 85vw, (max-width: 1470px) 40vw, 588px" />
          <div>
            <h2 id={id}>{title}</h2>
            <p>{body}</p>
          </div>
        </div>
      </section>
    ))}
    <div className="guide-actions">
      <Link className="pill" href="/katalog">Lihat Produk</Link>
      <Link className="more" href="/#faq">Pertanyaan umum</Link>
    </div>
  </article>;
}
