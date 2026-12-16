import type { ReactNode } from "react";

export default function CustomerLayout({ children }: { children: ReactNode }) {
  return <main className="mx-auto max-w-xl px-5 py-16 sm:py-28">{children}</main>;
}
