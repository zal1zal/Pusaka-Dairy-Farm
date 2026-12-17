import type { ReactNode } from "react";

export const metadata = {
  title: "Katalog produk",
  description: "Temukan produk susu kambing Pusaka berdasarkan kategori dan ukuran kemasan.",
};

export default function CatalogLayout({ children }: { children: ReactNode }) {
  return children;
}
