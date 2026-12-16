import type { ProductDetail } from "@/types/catalog";

function example(slug: string, name: string, volume: number, category: string,
                 packaging: string, description: string): ProductDetail {
  const cover = { url: `/assets/products/${slug}.webp`, alt_text: `Ilustrasi ${name}`, position: 0 };
  return {
    code: `example-${slug}`, slug, name, category, volume_ml: volume,
    packaging, description, storage: "Ikuti suhu penyimpanan yang tertera pada label.",
    price_idr: null, price_note: null, highlights: [], target_audience: [], links: [],
    cover, images: [cover, { url: "/assets/lifestyle/pour.webp", alt_text: "Ilustrasi penyajian susu", position: 1 }],
  };
}

export const examples = [
  example("original", "Original", 250, "Susu kambing", "Botol kecil", "Satu botol untuk menemani sarapan atau bekal siang."),
  example("cokelat", "Cokelat", 200, "Susu kambing", "Botol kecil", "Perpaduan susu kambing dan cokelat dalam kemasan satu porsi."),
  example("keluarga", "Paket Keluarga", 1000, "Paket susu", "4 botol × 250 ml", "Empat botol rasa original untuk dinikmati bersama keluarga."),
];
