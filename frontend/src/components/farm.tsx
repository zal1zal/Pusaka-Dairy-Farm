"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, useState } from "react";

export function Arrow() {
  return <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d="M4 12h16m-7-7 7 7-7 7" />
  </svg>;
}

const links = [["Beranda", "/"], ["Tentang Kami", "/#tentang"], ["Produk", "/katalog"],
  ["Edukasi", "/edukasi"], ["FAQ", "/#faq"]];

export function Navigation() {
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  const path = usePathname();
  return <header className="top" onKeyDown={e => {
    if (e.key === "Escape" && open) { setOpen(false); toggle.current?.focus(); }
  }} onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false); }}>
    <div className="wrap">
      <Link href="/" onClick={() => setOpen(false)}>
        <Image src="/assets/brand/logo.png" width={94} height={72} alt="Pusaka Farm" preload />
      </Link>
      <button ref={toggle} className="toggle" aria-label={open ? "Tutup menu" : "Buka menu"}
        aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}>
        <svg width="26" height="26" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d={open ? "M4 4L22 22M22 4L4 22" : "M2 6H24M2 13H24M2 20H24"} />
        </svg>
      </button>
      <nav id="menu" className={open ? "open" : ""}>
        {links.map(([text, url]) => <Link key={url} href={url} aria-current={path === url ? "page" : undefined}
          onClick={() => setOpen(false)}>{text}</Link>)}
      </nav>
      <Link className="pill shop" href="/panduan" onClick={() => setOpen(false)}>
        <svg width="20" height="22" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8" fill="none" aria-hidden="true">
          <path d="M4 7h16l1 14H3L4 7ZM8 10V6a4 4 0 0 1 8 0v4" />
        </svg>Cara Beli
      </Link>
    </div>
  </header>;
}

const slides = [
  { photo: "farm/hero", title: "Kebaikan Alami", line: "Susu Kambing", text: "Dari peternakan Pusaka Dairy Farm, hadir susu kambing untuk menemani keseharian keluarga Anda.", action: "Lihat Produk", href: "/katalog" },
  { photo: "farm/pasture", title: "Cerita dari", line: "Peternakan", text: "Kenali kehidupan kambing perah dan peran peternak di balik segelas susu.", action: "Kenali Kami", href: "#tentang" },
  { photo: "lifestyle/pour", title: "Segelas Susu", line: "di Rumah", text: "Pelajari cara menyimpan, mencairkan, dan menyajikan susu kambing untuk keluarga.", action: "Baca Panduan", href: "/edukasi" },
];

export function Hero() {
  const [index, setIndex] = useState(0);
  const slide = slides[index];
  return <section className={`hero scene${index}`} aria-label="Cerita Pusaka">
    <Image key={slide.photo} src={`/assets/${slide.photo}.webp`} fill sizes="100vw" preload={index === 0} alt="" />
    <div className="wrap">
      <div aria-live="polite" className="copy">
        <h1>{slide.title}<br />{slide.line}</h1>
        <p>{slide.text}</p>
        <Link className="pill light" href={slide.href}>{slide.action} <Arrow /></Link>
      </div>
      <div className="pager">
        <button aria-label="Cerita sebelumnya" onClick={() => setIndex((index + slides.length - 1) % slides.length)}><Arrow /></button>
        <button aria-label="Cerita berikutnya" onClick={() => setIndex((index + 1) % slides.length)}><Arrow /></button>
        <span>{index + 1} dari {slides.length}</span>
      </div>
    </div>
    <svg className="wave" viewBox="0 0 1440 72" preserveAspectRatio="none" aria-hidden="true">
      <path fill="currentColor" d="M0 50Q300 88 725 39T1440 26V72H0Z" />
    </svg>
  </section>;
}
