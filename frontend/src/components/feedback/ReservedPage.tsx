import { notFound } from "next/navigation";

// Preserve the planned URL without publishing a placeholder feature.
export default function ReservedPage() {
  notFound();
}
