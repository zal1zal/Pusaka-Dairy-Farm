const prompts = [
  ["Cara menyimpan susu", "Bagaimana cara menyimpan susu kambing?"],
  ["Produk dan harga", "Berapa harga produk susu kambing?"],
  ["Cara membeli", "Bagaimana cara beli susu kambing?"],
];

export default function QuickPromptChips({ send }: { send: (text: string) => void }) {
  return <div className="chat-prompts">
    {prompts.map(([label, message]) => <button key={label} type="button" onClick={() => send(message)}>
      {label}
    </button>)}
  </div>;
}
