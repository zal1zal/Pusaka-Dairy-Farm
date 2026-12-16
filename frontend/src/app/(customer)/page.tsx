import Image from "next/image";
import Link from "next/link";
import { Arrow, Hero } from "@/components/farm";
import { Questions } from "@/components/Questions";

export default function Home() {
  return <>
    <Hero />
    <section className="wrap split" id="tentang">
      <Image src="/assets/farm/pair.webp" alt="Dua kambing di bawah sinar matahari" width={1100} height={733} />
      <div>
        <p className="kicker">Tentang kami</p>
        <h2>Kenali Pusaka Dairy Farm</h2>
        <p>Kami ingin mendekatkan keluarga Indonesia dengan susu kambing. Ceritanya dimulai di kandang, dari memilih pakan hingga menyiapkan tempat yang bersih untuk pemerahan.</p>
        <p>Di sini, Anda bisa mengenal perjalanan susu kambing dan menemukan cara menikmatinya di rumah.</p>
        <Link className="more" href="/edukasi">Dari peternakan ke rumah <Arrow /></Link>
      </div>
    </section>
    <section className="mint"><div className="wrap split">
      <div><p className="kicker">Produk kami</p><h2>Susu kambing untuk meja makan Anda</h2>
        <p>Temukan pilihan kemasan, informasi harga, dan tautan ke toko resmi di katalog Pusaka.</p>
        <Link className="pill" href="/katalog">Buka Katalog <Arrow /></Link>
      </div>
      <Image src="/assets/lifestyle/milk.webp" alt="Susu dituang ke gelas kaca" width={1000} height={884} />
    </div></section>
    <section className="wrap split">
      <Image src="/assets/farm/goat.webp" alt="Kambing di padang rumput" width={1000} height={670} />
      <div id="faq" tabIndex={-1}><p className="kicker">Tanya Pusaka</p><h2>Sering ditanyakan</h2><Questions /></div>
    </section>
  </>;
}
