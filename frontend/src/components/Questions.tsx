import Link from "next/link";

export function Questions() {
  return <>
    <details><summary>Bagaimana cara membeli susu?</summary>
      <p>Buka <Link href="/katalog">katalog</Link>, pilih produk, lalu ikuti tautan Shopee atau Tokopedia yang tersedia. Pembayaran dilakukan di marketplace.</p></details>
    <details><summary>Bagaimana cara menyimpan susu?</summary>
      <p>Ikuti suhu penyimpanan dan tanggal kedaluwarsa pada kemasan. Simpan susu beku di freezer sampai siap dicairkan.</p></details>
    <details><summary>Ke mana saya bisa bertanya tentang pesanan?</summary>
      <p>Buka rincian pesanan di marketplace tempat Anda membeli susu. Gunakan fitur chat penjual agar tim toko bisa memeriksa pesanan Anda.</p></details>
  </>;
}
