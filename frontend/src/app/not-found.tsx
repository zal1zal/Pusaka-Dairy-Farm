import Link from "next/link";

export default function NotFound() {
  return (
    <section className="p-8">
      <h1 className="text-xl font-semibold">Halaman tidak tersedia</h1>
      <Link className="underline" href="/">Kembali ke beranda</Link>
    </section>
  );
}
