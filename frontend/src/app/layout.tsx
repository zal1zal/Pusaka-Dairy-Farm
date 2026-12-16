import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource/poppins/latin-400.css";
import "@fontsource/poppins/latin-500.css";
import "@fontsource/poppins/latin-600.css";
import "@fontsource/poppins/latin-700.css";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Pusaka Dairy Farm", template: "%s | Pusaka Dairy Farm" },
  description: "Kenali susu kambing Pusaka Dairy Farm, cara menyimpan dan menyajikannya, serta pilihan produk kami.",
  robots: { index: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="id"><body>{children}</body></html>;
}
