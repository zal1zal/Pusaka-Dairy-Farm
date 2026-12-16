import Link from "next/link";

export default function Guide() {
  return <article className="guide">
    <h1>Cara membeli susu</h1>
    <h2>Pilih produk</h2><p>Buka katalog dan pilih “Detail produk” untuk melihat kemasan serta petunjuk penyimpanan.</p>
    <h2>Kunjungi toko</h2><p>Tombol “Beli di” membawa Anda ke halaman produk. Jika tombol bertuliskan “Kunjungi toko”, cari nama dan ukuran produk di etalase toko resmi.</p>
    <h2>Periksa pengiriman</h2><p>Konfirmasi stok, harga akhir, dan pilihan pengiriman dingin dengan penjual sebelum membayar di marketplace.</p>
    <Link href="/katalog" className="pill">Lihat Produk</Link>
  </article>;
}
