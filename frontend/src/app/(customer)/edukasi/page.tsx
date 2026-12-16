import Image from "next/image";
import Link from "next/link";

export default function Education() {
  return <article className="guide">
    <h1>Dari peternakan ke rumah</h1>
    <Image src="/assets/farm/barn.webp" alt="Kambing perah di kandang" width={1500} height={1000} />
    <h2>Pemerahan</h2><p>Kebersihan tangan, ambing, dan wadah sangat penting saat pemerahan. Setelah diperah, susu perlu segera didinginkan agar bakteri tidak cepat berkembang.</p>
    <h2>Pasteurisasi dan pembekuan</h2><p>Pasteurisasi memanaskan susu pada suhu dan waktu tertentu untuk mengurangi mikroba berbahaya. Pembekuan membantu memperpanjang masa simpan, tetapi tidak menggantikan pasteurisasi. Periksa keterangan pada label sebelum minum.</p>
    <h2>Penyajian di rumah</h2><p>Cairkan susu beku di bagian pendingin kulkas, bukan di meja dapur. Tuang ke gelas bersih dan ikuti petunjuk pada kemasan untuk batas konsumsi setelah dibuka.</p>
    <Link className="pill" href="/#faq">Pertanyaan umum</Link>
  </article>;
}
