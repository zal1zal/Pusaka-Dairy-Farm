import Link from "next/link";

export default function MissingProduct() {
  return <section className="guide">
    <h1>Produk tidak ditemukan</h1>
    <Link className="pill" href="/katalog">Kembali ke katalog</Link>
  </section>;
}
