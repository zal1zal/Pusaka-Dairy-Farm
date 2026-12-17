"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/services/api";
import { askPusaka } from "@/services/chatbotService";
import type { ChatTurn } from "@/types/chat";
import ChatMessage from "./ChatMessage";
import QuickPromptChips from "./QuickPromptChips";
import "./chat.css";

export default function ChatWidget() {
  const dialog = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const active = useRef<AbortController | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState("");
  const [failure, setFailure] = useState("");

  useEffect(() => () => active.current?.abort(), []);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [turns, pending, failure]);

  function clear() {
    active.current?.abort();
    active.current = null;
    setTurns([]);
    setFailure("");
    setPending("");
    setDraft("");
    input.current?.focus();
  }

  async function send(text: string) {
    const message = text.trim();
    if (!message || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setFailure("");
    setDraft("");
    setPending(message);
    input.current?.focus();
    try {
      const reply = await askPusaka(message, turns, controller.signal);
      if (!controller.signal.aborted) {
        setTurns([...turns.slice(-38), { role: "user", content: message, blocked: reply.blocked }, reply]);
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      setDraft(message);
      setFailure(error instanceof ApiError && error.status === 429
        ? "Terlalu banyak pertanyaan. Tunggu sebentar, ya."
        : "Pesan belum terjawab. Periksa koneksi dan coba lagi.");
    } finally {
      if (active.current === controller) {
        active.current = null;
        setPending("");
      }
    }
  }

  const close = () => dialog.current?.close();
  return <>
    <button type="button" className="chat-launch" aria-label="Tanya Pusaka" aria-haspopup="dialog"
      onClick={() => { dialog.current?.showModal(); input.current?.focus(); }}>
      <svg aria-hidden="true" viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M5 18a9 9 0 1 1 4 2.5L3 22zM8 10h8m-8 4h5" />
      </svg>
      <span>Tanya Pusaka</span>
    </button>
    <dialog ref={dialog} className="chat-window" aria-labelledby="chat-title">
      <header>
        <Image src="/assets/brand/logo-white.png" alt="" width={56} height={43} />
        <h2 id="chat-title">Tanya Pusaka</h2>
        <button type="button" aria-label="Tutup percakapan" onClick={close}>×</button>
      </header>
      <div className="chat-log" ref={log}>
        <div className="bubble assistant">Halo! Saya asisten virtual Pusaka. Mau tanya apa tentang susu kambing?</div>
        {!turns.length && !pending && !failure && <QuickPromptChips send={send} />}
        <div role="log" aria-label="Percakapan" aria-live="polite">
          {turns.map((turn, i) => <ChatMessage key={i} turn={turn} close={close} />)}
        </div>
        {pending && <>
          <div className="bubble user">{pending}</div>
          <p className="chat-typing" role="status">Pusaka sedang menjawab…</p>
        </>}
        {failure && <p role="alert">{failure}</p>}
      </div>
      <form onSubmit={e => { e.preventDefault(); void send(draft); }}>
        <input ref={input} aria-label="Pertanyaan" placeholder="Tulis pertanyaan…" maxLength={500}
          autoComplete="off" readOnly={!!pending} value={draft}
          onChange={e => { setDraft(e.target.value); setFailure(""); }} />
        <button disabled={!!pending || !draft.trim()}>{failure ? "Coba lagi" : "Kirim"}</button>
      </form>
      <div className="chat-note">
        <span>Jangan kirim data pribadi.</span>
        <button type="button" onClick={clear}>Hapus chat</button>
      </div>
    </dialog>
  </>;
}
