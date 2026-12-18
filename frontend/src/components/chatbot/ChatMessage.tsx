import Link from "next/link";
import type { ChatTurn } from "@/types/chat";

const labels = { "/katalog": "Lihat katalog", "/edukasi": "Baca panduan", "/panduan": "Cara beli" };

export default function ChatMessage({ turn, close }: { turn: ChatTurn; close: () => void }) {
  return <div className={`bubble ${turn.role}`}>
    <span className="sr-only">{turn.role === "user" ? "Anda" : "Pusaka"}: </span>
    <p style={{ whiteSpace: "pre-line" }}>{turn.content}</p>
    {!!turn.sources?.length && <small>Sumber: {turn.sources.join(", ")}</small>}
    {turn.destination && <Link href={turn.destination} onClick={close}>{labels[turn.destination]}</Link>}
  </div>;
}
