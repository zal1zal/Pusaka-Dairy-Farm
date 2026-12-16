import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import "./farm.css";
import { Navigation } from "@/components/farm";

export default function CustomerLayout({ children }: { children: ReactNode }) {
  const whatsapp = process.env.PUSAKA_PUBLIC_WHATSAPP;
  const instagram = process.env.PUSAKA_PUBLIC_INSTAGRAM;
  return <div className="farm">
    <a className="skip" href="#utama">Lewati ke konten</a>
    <Navigation />
    <main id="utama">{children}</main>
    <footer><div className="wrap">
      <Link href="/"><Image src="/assets/brand/logo-white.png" alt="Pusaka Farm" width={92} height={71} /></Link>
      <div><strong>Jelajahi</strong><Link href="/#tentang">Tentang kami</Link>
        <Link href="/katalog">Katalog produk</Link><Link href="/edukasi">Edukasi</Link></div>
      <div><strong>Bantuan</strong><Link href="/panduan">Cara beli</Link>
        <Link href="/#faq">Pertanyaan umum</Link>
        {whatsapp && /^[1-9]\d{7,14}$/.test(whatsapp) &&
          <a href={`https://wa.me/${whatsapp}`}>WhatsApp</a>}
        {instagram && /^(?!.*\.\.)[\w](?:[\w.]{0,28}[\w])?$/.test(instagram) &&
          <a href={`https://www.instagram.com/${instagram}/`}>Instagram</a>}
      </div>
      <small>© Pusaka Dairy Farm<br />Foto dan contoh kemasan<br />digunakan sebagai ilustrasi.</small>
    </div></footer>
  </div>;
}
