"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <section className="p-8">
      <h1 className="text-xl font-semibold">Halaman gagal dimuat</h1>
      <button className="min-h-11 cursor-pointer underline" onClick={reset}>Coba lagi</button>
    </section>
  );
}
