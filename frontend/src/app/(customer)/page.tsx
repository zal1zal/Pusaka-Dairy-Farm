import Image from "next/image";
import Link from "next/link";
import { Arrow } from "@/components/farm";
import { FarmStories } from "@/components/FarmStories";
import { Questions } from "@/components/Questions";
import "./story.css";

const journey = [
  ["milking", "Pemerahan", "pemerahan"],
  ["handling", "Pasteurisasi dan pembekuan", "pasteurisasi"],
  ["pour", "Penyajian di rumah", "penyajian"],
];

function Scene({ photo, sizes = "100vw" }: { photo: string; sizes?: string }) {
  return <div className="scene">
    <Image src={`/assets/story/${photo}.webp`} fill sizes={sizes} alt="" />
  </div>;
}

export default function Home() {
  return <article className="story">
    <section className="panorama morning">
      <link rel="preload" as="image" href="/assets/story/herd-mobile.webp" media="(max-width: 700px)" />
      <link rel="preload" as="image" href="/assets/story/herd.webp" media="(width > 700px)" />
      <picture className="scene">
        <source media="(max-width: 700px)" srcSet="/assets/story/herd-mobile.webp" />
        <Image src="/assets/story/herd.webp" unoptimized fill loading="eager" fetchPriority="high" alt="" />
      </picture>
      <div className="wrap">
        <h1>Susu Kambing dari Pusaka</h1>
        <p>Ikuti perjalanan susu kambing dari peternakan kami hingga ke meja makan Anda.</p>
        <div className="actions">
          <a className="pill light" href="#tentang">Kenali Pusaka <Arrow /></a>
          <Link className="more" href="/katalog">Lihat Produk <Arrow /></Link>
        </div>
      </div>
    </section>

    <section className="wrap spread" id="tentang">
      <Scene photo="portrait" sizes="(max-width: 700px) 88vw, 42vw" />
      <div>
        <h2>Cerita Pusaka</h2>
        <p>Kami ingin mendekatkan keluarga Indonesia dengan susu kambing. Cerita Pusaka bermula di kandang, dari rumput yang dipilih untuk pakan hingga persiapan menjelang pemerahan.</p>
        <a className="more" href="#perjalanan">Ikuti perjalanan susu <Arrow /></a>
      </div>
    </section>

    <section id="perjalanan">
      <div className="wrap">
        <h2>Dari peternakan ke rumah</h2>
        <ol>{journey.map(([photo, title, id]) =>
          <li key={id}><Link href={`/edukasi#${id}`}>
            <Scene photo={photo} sizes="(max-width: 700px) 88vw, 28vw" />
            <span>{title} <Arrow /></span>
          </Link></li>)}</ol>
      </div>
    </section>

    <FarmStories />

    <section className="wrap spread" id="komitmen">
      <div>
        <h2>Komitmen kami</h2>
        <details><summary>Kebersihan saat pemerahan</summary>
          <p>Kebersihan tangan, ambing, dan wadah penting sejak tetes pertama.</p>
          <Link className="more" href="/edukasi#pemerahan">Kenali pemerahan <Arrow /></Link>
        </details>
        <details><summary>Penanganan susu</summary>
          <p>Pasteurisasi menggunakan panas untuk mengurangi mikroba berbahaya. Pembekuan membantu memperpanjang masa simpan susu.</p>
          <Link className="more" href="/edukasi#pasteurisasi">Pelajari prosesnya <Arrow /></Link>
        </details>
        <details><summary>Informasi produk yang jelas</summary>
          <p>Periksa ukuran kemasan dan harga di katalog sebelum memilih produk.</p>
          <Link className="more" href="/katalog">Lihat pilihan produk <Arrow /></Link>
        </details>
      </div>
      <Scene photo="handling" sizes="(max-width: 700px) 88vw, 42vw" />
    </section>

    <section className="panorama milk">
      <Scene photo="pour" />
      <div className="wrap">
        <h2>Produk kami</h2>
        <p>Temukan susu kambing pasteurisasi beku dalam ukuran yang sesuai untuk keluarga Anda.</p>
        <Link className="pill light" href="/katalog">Buka Katalog <Arrow /></Link>
      </div>
    </section>

    <section className="wrap reading">
      <h2>Cerita dan edukasi</h2>
      <div>
        <Link href="/edukasi#pasteurisasi">
          <Scene photo="milking" sizes="(max-width: 700px) 88vw, 42vw" />
          <span>Apa yang terjadi setelah susu diperah? <Arrow /></span>
        </Link>
        <Link href="/edukasi#penyajian">
          <Scene photo="table" sizes="(max-width: 700px) 88vw, 42vw" />
          <span>Cara mencairkan dan menyajikan susu beku <Arrow /></span>
        </Link>
      </div>
    </section>
    <section className="wrap spread" id="faq" tabIndex={-1}>
      <h2>Sering ditanyakan</h2>
      <div><Questions /></div>
    </section>

    <section className="panorama breakfast">
      <Scene photo="table" />
      <div className="wrap">
        <h2>Sajikan di rumah</h2>
        <div className="actions">
          <Link className="pill light" href="/katalog">Lihat Produk <Arrow /></Link>
          <Link className="more" href="/panduan">Cara Beli <Arrow /></Link>
        </div>
      </div>
    </section>
  </article>;
}
