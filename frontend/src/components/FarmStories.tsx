"use client";

import Image from "next/image";
import { useState } from "react";
import { Arrow } from "./farm";

const stories = [
  ["feed", "Menyiapkan pakan", "Seikat rumput segar dibawa ke kandang. Kambing-kambing menjulurkan kepala dari sela pagar untuk meraih pucuk daun."],
  ["care", "Merawat anak kambing", "Di sudut kandang, seekor anak kambing mendekat. Saat seperti ini memberi kesempatan untuk memperhatikan gerak dan nafsu makannya."],
  ["milking", "Sebelum pemerahan", "Ember dan wadah susu sudah berjajar di meja. Sebelum mulai memerah, peternak perlu memastikan tangan, ambing, dan wadah bersih."],
];

export function FarmStories() {
  const [index, setIndex] = useState(0);
  const [photo, title, copy] = stories[index];
  return <section id="kehidupan">
    <div className="scene">
      <Image key={photo} src={`/assets/story/${photo}.webp`} fill sizes="100vw" alt="" />
    </div>
    <div className="vignette">
      <h2>Kehidupan di peternakan</h2>
      <div role="status" aria-atomic="true">
        <h3>{title}</h3>
        <p>{copy}</p>
        <span>{index + 1} / {stories.length}</span>
      </div>
      <div className="turn">
        <button aria-label="Cerita sebelumnya" onClick={() => setIndex((index + stories.length - 1) % stories.length)}><Arrow /></button>
        <button aria-label="Cerita berikutnya" onClick={() => setIndex((index + 1) % stories.length)}><Arrow /></button>
      </div>
    </div>
  </section>;
}
