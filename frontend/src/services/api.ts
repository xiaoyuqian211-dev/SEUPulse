import type { DailySummary, EvaluationSummary, HotTopic, LLMStatus, LLMTestResponse, Note, PipelineLog, TopicDetail } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";
const BACKEND_BASE = API_BASE.replace(/\/api\/?$/, "");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `请求失败: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function assetUrl(path?: string | null): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;

  let normalized = path.replace(/\\/g, "/").trim();
  normalized = normalized.replace(/^\/+/, "");
  normalized = normalized.replace(/^backend\//, "");
  normalized = normalized.replace(/^data\//, "assets/");
  normalized = normalized.replace(/^static\/images\//, "assets/images/");
  normalized = normalized.replace(/^\/?assets\//, "assets/");
  if (normalized.startsWith("images/")) {
    normalized = `assets/${normalized}`;
  }
  if (!normalized.startsWith("assets/")) {
    normalized = `assets/images/${normalized.split("/").pop() || normalized}`;
  }

  return `${BACKEND_BASE}/${normalized}`;
}

export const api = {
  health: () => request<{ status: string; service: string }>("/health"),
  runPipeline: () => request<Record<string, unknown>>("/pipeline/run", { method: "POST" }),
  hotlist: (limit = 10, category?: string) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (category) params.set("category", category);
    return request<{ items: HotTopic[]; total: number }>(`/hotlist?${params.toString()}`);
  },
  topicDetail: (topicId: string) => request<TopicDetail>(`/topics/${topicId}`),
  notes: (page = 1, pageSize = 20) => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize)
    });
    return request<{ items: Note[]; page: number; page_size: number; total: number }>(`/notes?${params.toString()}`);
  },
  riskTopics: () => request<{ items: HotTopic[]; total: number }>("/risk-topics"),
  dailySummary: () => request<DailySummary>("/summary/daily"),
  evaluationSummary: () => request<EvaluationSummary>("/evaluation/summary"),
  llmStatus: () => request<LLMStatus>("/llm/status"),
  llmTest: (payload?: { topic_name?: string; category?: string; sample_text?: string }) =>
    request<LLMTestResponse>("/llm/test", { method: "POST", body: JSON.stringify(payload || {}) }),
  logs: () => request<{ items: PipelineLog[]; total: number }>("/logs")
};
