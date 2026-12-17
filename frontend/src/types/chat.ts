export type ChatTurn = {
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  destination?: "/katalog" | "/edukasi" | "/panduan";
  blocked?: boolean;
};
