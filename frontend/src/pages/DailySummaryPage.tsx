import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { DailySummary } from "../types";

function providerLabel(provider?: string) {
  if (provider === "api") return "远程大模型生成";
  if (provider === "mock_fallback") return "API 失败，已使用本地 Mock 兜底";
  return "本地 Mock LLM";
}

export function DailySummaryPage() {
  const [summary, setSummary] = useState<DailySummary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .dailySummary()
      .then(setSummary)
      .catch((err) => setError(err instanceof Error ? err.message : "加载失败"));
  }, []);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Daily Briefing</p>
          <h1>今日东南大学热点摘要</h1>
        </div>
      </div>
      {error && <div className="notice error">{error}</div>}
      {!summary ? (
        <div className="notice">正在生成日报摘要...</div>
      ) : (
        <>
          <div className="panel">
            <h2>{summary.date}</h2>
            <p className="lead">{summary.summary}</p>
            {summary.overall_trend && <p>{summary.overall_trend}</p>}
            {summary.risk_overview && <p>{summary.risk_overview}</p>}
          </div>
          <div className="two-column">
            <div className="panel">
              <h2>高热话题</h2>
              <ul className="clean-list">
                {(summary.high_heat_topics || summary.highlights).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="panel">
              <h2>风险关注</h2>
              <ul className="clean-list">
                {summary.risk_focus.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
          <div className="panel">
            <h2>建议行动</h2>
            <ul className="clean-list">
              {(summary.action_suggestions || []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            <p className="meta-row">生成方式：{providerLabel(summary.llm_provider)}</p>
          </div>
        </>
      )}
    </section>
  );
}
