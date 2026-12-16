import Link from "next/link";
import Image from "next/image";

export const metadata = {
  title: "Cara membeli susu",
  description: "Panduan memilih ukuran kemasan, membuka toko resmi dan mengonfirmasi pengiriman di marketplace.",
};

export default function Guide() {
  return <article className="wrap split purchase">
    <Image src="/assets/lifestyle/milk.webp" alt="Susu dalam gelas kaca" width={1000} height={884} sizes="(max-width: 740px) 90vw, 45vw" preload />
    <div>
    <h1>Cara membeli susu</h1>
    <ol>
      <li><h2>Pilih produk</h2><p>Buka katalog dan pilih nama produk untuk melihat kemasan serta petunjuk penyimpanan. Produk bertanda “Contoh” tidak dijual.</p></li>
      <li><h2>Kunjungi toko</h2><p>Tombol “Beli di” membawa Anda ke halaman produk. Jika tombol bertuliskan “Kunjungi toko”, cari nama dan ukuran produk di etalase toko resmi.</p></li>
      <li><h2>Periksa pengiriman</h2><p>Konfirmasi stok, harga akhir, dan pilihan pengiriman dingin dengan penjual sebelum membayar di marketplace.</p></li>
    </ol>
    <Link href="/katalog" className="pill">Lihat Produk</Link>
    </div>
  </article>;
}
