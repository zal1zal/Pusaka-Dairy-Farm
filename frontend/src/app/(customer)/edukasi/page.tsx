import Image from "next/image";
import Link from "next/link";

export const metadata = {
  title: "Mengenal susu kambing",
  description: "Kenali pemerahan, pasteurisasi, pembekuan dan cara menyajikan susu kambing di rumah.",
};

export default function Education() {
  return <article>
    <header className="mint"><div className="wrap split">
      <div><h1>Dari peternakan ke rumah</h1>
        <p>Bagaimana susu kambing ditangani setelah diperah? Kenali prosesnya sebelum Anda menyajikannya di rumah.</p>
      </div>
      <Image src="/assets/farm/barn.webp" alt="Kambing perah di kandang" width={1500} height={1000} sizes="(max-width: 740px) 90vw, 45vw" preload />
    </div></header>
    <div className="guide">
    <h2>Pemerahan</h2><p>Kebersihan tangan, ambing, dan wadah sangat penting saat pemerahan. Setelah diperah, susu perlu segera didinginkan agar bakteri tidak cepat berkembang.</p>
    <h2>Pasteurisasi dan pembekuan</h2><p>Pasteurisasi memanaskan susu pada suhu dan waktu tertentu untuk mengurangi mikroba berbahaya. Pembekuan membantu memperpanjang masa simpan, tetapi tidak menggantikan pasteurisasi. Periksa keterangan pada label sebelum minum.</p>
    <Image src="/assets/lifestyle/pour.webp" alt="Menuang susu ke dalam gelas" width={1200} height={800} sizes="(max-width: 800px) 87vw, 760px" className="my-10 max-h-80 object-cover" />
    <h2>Penyajian di rumah</h2><p>Cairkan susu beku di bagian pendingin kulkas, bukan di meja dapur. Tuang ke gelas bersih dan ikuti petunjuk pada kemasan untuk batas konsumsi setelah dibuka.</p>
    <Link className="pill" href="/#faq">Pertanyaan umum</Link>
    </div>
  </article>;
}
