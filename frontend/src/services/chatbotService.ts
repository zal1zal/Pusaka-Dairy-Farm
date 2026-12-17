import { ApiError, requestJson } from "@/services/api";
import type { ChatTurn } from "@/types/chat";

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function decode(body: unknown): ChatTurn {
  const data = record(body) && body.data;
  if (!record(data) || typeof data.reply !== "string" || !data.reply.trim() ||
      typeof data.guardrail_action !== "string" || !Array.isArray(data.citations)) {
    throw new ApiError("invalid");
  }
  const sources = data.citations.map(source => {
    if (!record(source) || typeof source.source_title !== "string") throw new ApiError("invalid");
    return source.source_title;
  });
  const blocked = data.guardrail_action.startsWith("blocked_");
  return {
    role: "assistant", content: data.reply, sources: [...new Set(sources)], blocked,
    destination: blocked ? undefined : data.intent === "purchase_and_order_info" ? "/panduan" :
      ["dosage_and_serving_guide", "nutrition_education"].includes(String(data.intent)) ?
        "/edukasi" : "/katalog",
  };
}

export function askPusaka(message: string, turns: ChatTurn[], signal: AbortSignal) {
  const history = turns.filter(turn => !turn.blocked).slice(-4)
    .map(({ role, content }) => ({ role, content: Array.from(content).slice(0, 1000).join("") }));
  return requestJson("/api/v1/chat", decode, {
    method: "POST", signal, json: { message, conversation_history: history },
  });
}
