import type { PipelineLog } from "../types";

function statusClass(status: string) {
  if (status === "failed") return "failed";
  if (status === "running") return "running";
  return "success";
}

export function AgentTimeline({ logs }: { logs: PipelineLog[] }) {
  return (
    <div className="timeline">
      {logs.map((log) => (
        <div className="timeline-item" key={log.id}>
          <div className={`dot ${statusClass(log.status)}`} />
          <div>
            <div className="timeline-head">
              <strong>{log.agent_name}</strong>
              <span>{log.duration_ms != null ? `${log.duration_ms.toFixed(1)} ms` : "进行中"}</span>
            </div>
            <div className="timeline-meta">
              <span>{log.stage || "unknown"}</span>
              <span>状态: {log.status}</span>
              <span>输入: {log.input_count ?? "-"}</span>
              <span>输出: {log.output_count ?? "-"}</span>
            </div>
            <p>{log.message}</p>
            <small>{log.created_at ? new Date(log.created_at).toLocaleString() : ""}</small>
          </div>
        </div>
      ))}
    </div>
  );
}
