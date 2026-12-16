"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, checkDatabase, checkHealth } from "@/services/api";

const databaseLabels = {
  ready: "Siap",
  not_configured: "Belum dikonfigurasi",
  unavailable: "Tidak tersedia",
};

function describeError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.kind === "http") return `Kesalahan HTTP ${error.status}`;
    if (error.kind === "timeout") return "Waktu habis";
    if (error.kind === "invalid") return "Respons tidak valid";
  }
  return "Tidak terhubung";
}

export default function Home() {
  const [attempt, setAttempt] = useState(0);
  const [backend, setBackend] = useState<string>();
  const [database, setDatabase] = useState<string>();

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    async function check() {
      try {
        await checkHealth(signal);
      } catch (error) {
        if (!signal.aborted) {
          setBackend(describeError(error));
          setDatabase("Belum diperiksa");
        }
        return;
      }
      if (signal.aborted) return;
      setBackend("Terhubung");
      try {
        const state = await checkDatabase(signal);
        if (!signal.aborted) setDatabase(databaseLabels[state]);
      } catch (error) {
        if (!signal.aborted) setDatabase(describeError(error));
      }
    }
    void check();
    return () => controller.abort();
  }, [attempt]);

  function retry() {
    setBackend(undefined);
    setDatabase(undefined);
    setAttempt((current) => current + 1);
  }

  return (
    <main className="mx-auto max-w-xl px-5 py-16">
      <p className="mb-2 text-sm font-medium text-teal-800">Lingkungan pengembangan</p>
      <h1 className="text-3xl font-semibold tracking-tight">Pusaka Dairy Farm</h1>
      <section className="mt-8 rounded-2xl border border-teal-900/15 bg-white p-5 sm:p-7">
        <h2 className="text-lg font-semibold">Status koneksi</h2>
        <dl aria-live="polite" className="my-4 divide-y divide-teal-900/10">
          {[
            ["Frontend", "Aktif"],
            ["Backend", backend ?? "Memeriksa…"],
            ["Database", database ?? (backend ? "Memeriksa…" : "Menunggu API")],
          ].map(([label, value]) => (
            <div key={label} className="flex flex-wrap justify-between gap-x-3 py-3">
              <dt>{label}</dt>
              <dd className="font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        <button onClick={retry} disabled={!database}
          className="min-h-11 cursor-pointer rounded-lg bg-teal-900 px-5 font-medium text-white hover:bg-teal-800 disabled:cursor-wait disabled:bg-slate-600">
          Periksa lagi
        </button>
      </section>
      <Link href="/katalog" className="mt-5 inline-flex min-h-11 items-center font-semibold underline underline-offset-4">
        Lihat katalog produk
      </Link>
    </main>
  );
}
