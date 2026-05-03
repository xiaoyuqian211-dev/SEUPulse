import type { Sentiment } from "../types";

const labels: Record<Sentiment, string> = {
  positive: "正向",
  neutral: "中性",
  negative: "负向"
};

export function SentimentBadge({ sentiment }: { sentiment: Sentiment }) {
  return <span className={`badge sentiment-${sentiment}`}>{labels[sentiment] || sentiment}</span>;
}
