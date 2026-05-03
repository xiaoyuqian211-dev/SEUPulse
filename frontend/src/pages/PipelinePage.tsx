import { useEffect, useState } from "react";
import { AgentTimeline } from "../components/AgentTimeline";
import { api } from "../services/api";
import type { LLMStatus, PipelineLog } from "../types";

const agents = [
  { name: "Data Loader Agent", stage: "data_loader", label: "离线数据导入" },
  { name: "Cleaner Agent", stage: "cleaner", label: "文本清洗与去重" },
  { name: "OCR Agent", stage: "ocr", label: "图片文字提取" },
  { name: "Vision Understanding Agent", stage: "vision", label: "图像场景理解" },
  { name: "Multimodal Fusion Agent", stage: "fusion", label: "图文融合表示" },
  { name: "Text Understanding Agent", stage: "text_understanding", label: "语义与风险识别" },
  { name: "Topic Mining Agent", stage: "topic_mining", label: "热点话题聚合" },
  { name: "Ranking Agent", stage: "ranking", label: "热度评分排序" },
  { name: "Report Generation Agent", stage: "report_generation", label: "摘要与处置建议生成" }
];

function statusLabel(status?: string) {
  if (status === "running") return "运行中";
  if (status === "success") return "成功";
  if (status === "failed") return "失败";
  return "等待运行";
}

function statusClass(status?: string) {
  if (status === "running") return "running";
  if (status === "success") return "success";
  if (status === "failed") return "failed";
  return "waiting";
}

export function PipelinePage() {
  const [logs, setLogs] = useState<PipelineLog[]>([]);
  const [llmStatus, setLlmStatus] = useState<LLMStatus | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    const [data, status] = await Promise.all([api.logs(), api.llmStatus()]);
    setLogs(data.items);
    setLlmStatus(status);
  }

  async function run() {
    setRunning(true);
    setError("");
    try {
      await api.runPipeline();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "运行失败");
    } finally {
      setRunning(false);
    }
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "加载失败"));
  }, []);

  const latestRunId = logs[0]?.run_id;
  const latestLogs = latestRunId ? logs.filter((log) => log.run_id === latestRunId) : [];
  const timelineLogs = [...latestLogs].sort((a, b) => a.id - b.id);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Agent Pipeline</p>
          <h1>智能体流水线</h1>
        </div>
        <button className="primary-btn" onClick={run} disabled={running}>
          {running ? "运行中..." : "重新运行"}
        </button>
      </div>
      {error && <div className="notice error">{error}</div>}
      {llmStatus && (
        <div className="panel">
          <h2>大模型服务状态</h2>
          <div className="metric-grid">
            <div className="metric"><span>Provider</span><strong>{llmStatus.provider}</strong></div>
            <div className="metric"><span>API Base</span><strong>{llmStatus.api_base_configured ? "已配置" : "未配置"}</strong></div>
            <div className="metric"><span>API Key</span><strong>{llmStatus.api_key_configured ? "已配置" : "未配置"}</strong></div>
            <div className="metric"><span>Model</span><strong>{llmStatus.model_name || "-"}</strong></div>
          </div>
        </div>
      )}
      <div className="agent-grid">
        {agents.map((agent) => (
          <div className={`agent-cell ${statusClass(latestLogs.find((log) => log.agent_name === agent.name)?.status)}`} key={agent.name}>
            {(() => {
              const latest = latestLogs.find((log) => log.agent_name === agent.name);
              return (
                <>
                  <div className="agent-cell-head">
                    <strong>{agent.name}</strong>
                    <span className={`status-pill ${statusClass(latest?.status)}`}>{statusLabel(latest?.status)}</span>
                  </div>
                  <p>{agent.label}</p>
                  <div className="agent-stats">
                    <span>阶段: {latest?.stage || agent.stage}</span>
                    <span>输入: {latest?.input_count ?? "-"}</span>
                    <span>输出: {latest?.output_count ?? "-"}</span>
                    <span>耗时: {latest?.duration_ms != null ? `${latest.duration_ms.toFixed(1)} ms` : "-"}</span>
                  </div>
                  <small>{latest?.created_at ? new Date(latest.created_at).toLocaleString() : ""}</small>
                  <p className="agent-message">{latest?.message || "暂无运行日志"}</p>
                </>
              );
            })()}
          </div>
        ))}
      </div>
      <div className="panel">
        <h2>最近一次运行日志</h2>
        {timelineLogs.length ? <AgentTimeline logs={timelineLogs} /> : <p>暂无流水线日志。</p>}
      </div>
    </section>
  );
}
