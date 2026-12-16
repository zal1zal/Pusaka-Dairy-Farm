"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

export function Arrow() {
  return <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d="M4 12h16m-7-7 7 7-7 7" />
  </svg>;
}

const groups = [
  { label: "Tentang Kami", photo: "farm/goat", intro: "Kenali keseharian kami di Pusaka.", links: [
    ["Cerita Pusaka", "/#tentang"], ["Kehidupan di Peternakan", "/#kehidupan"], ["Komitmen Kami", "/#komitmen"],
  ] },
  { label: "Dari Peternakan", photo: "farm/barn", intro: "Ikuti perjalanan susu hingga ke rumah.", links: [
    ["Perjalanan Susu", "/#perjalanan"], ["Pemerahan", "/edukasi#pemerahan"], ["Pasteurisasi dan Pembekuan", "/edukasi#pasteurisasi"],
  ] },
  { label: "Produk", href: "/katalog" },
  { label: "Edukasi", photo: "lifestyle/pour", intro: "Pelajari cara menyajikan susu kambing.", links: [
    ["Semua Panduan", "/edukasi"], ["Penyajian", "/edukasi#penyajian"], ["FAQ", "/#faq"],
  ] },
];

function Menu({ mobile = false }: { mobile?: boolean }) {
  const path = usePathname();
  const [active, setActive] = useState("");
  const nav = useRef<HTMLElement>(null);
  const hover = useRef<number | undefined>(undefined);
  useEffect(() => () => clearTimeout(hover.current), []);
  useEffect(() => {
    if (!active || mobile) return;
    function dismiss(event: Event) {
      if (!nav.current?.contains(event.target as Node)) setActive("");
    }
    function escape(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      clearTimeout(hover.current);
      const trigger = nav.current?.querySelector<HTMLButtonElement>('[aria-expanded="true"]');
      if (trigger?.parentElement?.contains(document.activeElement)) trigger.focus();
      setActive("");
    }
    document.addEventListener("keydown", escape);
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("focusin", dismiss);
    return () => {
      document.removeEventListener("keydown", escape);
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("focusin", dismiss);
    };
  }, [active, mobile]);

  return <nav ref={nav} aria-label="Utama">
    {groups.map(({label, links, href, photo, intro}) => href ?
      <Link key={label} href={href} aria-current={path === href ? "page" : undefined} onClick={() => setActive("")}>{label}</Link> :
      <div key={label} onPointerLeave={event => {
        if (!mobile && event.pointerType === "mouse" && active === label &&
            !event.currentTarget.contains(document.activeElement)) setActive("");
      }}>
        <button aria-expanded={active === label}
          onPointerEnter={event => {
            if (!mobile && event.pointerType === "mouse") {
              hover.current = window.setTimeout(() => {
                if (!nav.current?.querySelector(".farm-links:focus-within")) setActive(label);
              }, 180);
            }
          }}
          onPointerLeave={() => clearTimeout(hover.current)}
          onClick={() => { clearTimeout(hover.current); setActive(active === label ? "" : label); }}>
          {label}<svg width="14" height="10" aria-hidden="true"><path d="M1 2l6 6 6-6" stroke="currentColor" strokeWidth="2" fill="none" /></svg>
        </button>
        {active === label && <div className="farm-links">
          {!mobile && <>
            <Image src={`/assets/${photo}.webp`} alt="" width={300} height={160} />
            <p>{intro}</p>
          </>}
          <div>{links?.map(([title, url]) =>
            <Link key={url} href={url} onClick={() => setActive("")}>{title}<Arrow /></Link>)}</div>
        </div>}
      </div>)}
    {mobile && <Link href="/panduan">Cara Beli</Link>}
  </nav>;
}

export function Navigation() {
  const path = usePathname();
  const drawer = useRef<HTMLDialogElement>(null);
  const logo = useRef<HTMLAnchorElement>(null);
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const desktop = matchMedia("(width > 960px)");
    function resize() {
      if (desktop.matches && drawer.current?.open) {
        drawer.current.close();
        logo.current?.focus({preventScroll: true});
      }
    }
    function scroll() { setScrolled(scrollY > 16); }
    scroll();
    desktop.addEventListener("change", resize);
    window.addEventListener("scroll", scroll);
    return () => {
      desktop.removeEventListener("change", resize);
      window.removeEventListener("scroll", scroll);
    };
  }, []);
  useEffect(() => {
    drawer.current?.close();
  }, [path]);

  return <header className="top" data-home={path === "/"} data-clear={path === "/" && !scrolled}>
    <div className="wrap">
      <Link ref={logo} href="/">
        <Image src="/assets/brand/logo.png" width={94} height={72} alt="Pusaka Farm" loading="eager" />
      </Link>
      <Menu key={path} />
      <Link className="pill shop" href="/panduan">Cara Beli <Arrow /></Link>
      <button className="toggle" aria-label="Buka menu" aria-haspopup="dialog" onClick={() => {
        drawer.current?.showModal();
        setOpen(true);
      }}>
        <svg width="26" height="26" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M2 6H24M2 13H24M2 20H24" />
        </svg>
      </button>
      <dialog ref={drawer} aria-label="Menu" onClose={() => setOpen(false)}
        onClick={event => {
          if (event.target === event.currentTarget || (event.target as Element).closest("a")) drawer.current?.close();
        }}>
        <div>
          <button aria-label="Tutup menu" onClick={() => drawer.current?.close()}>×</button>
          {open && <Menu mobile />}
        </div>
      </dialog>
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
