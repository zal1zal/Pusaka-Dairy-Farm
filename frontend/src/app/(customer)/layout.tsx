import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import "./farm.css";
import { Navigation } from "@/components/farm";

export default function CustomerLayout({ children }: { children: ReactNode }) {
  return <div className="farm">
    <a className="skip" href="#utama">Lewati ke konten</a>
    <Navigation />
    <main id="utama">{children}</main>
    <footer><div className="wrap">
      <Link href="/"><Image src="/assets/brand/logo-white.png" alt="Pusaka Farm" width={92} height={71} /></Link>
      <div><Link href="/#tentang">Tentang Kami</Link><Link href="/katalog">Produk</Link>
        <Link href="/edukasi">Edukasi</Link><Link href="/panduan">Panduan Pembelian</Link></div>
      <small>© Pusaka Dairy Farm<br />Foto digunakan sebagai ilustrasi.</small>
    </div></footer>
  </div>;
}
