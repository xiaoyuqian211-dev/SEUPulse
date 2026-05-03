import { useEffect, useState } from "react";
import { HotTopicCard } from "../components/HotTopicCard";
import { api } from "../services/api";
import type { HotTopic } from "../types";

export function HotlistPage() {
  const [topics, setTopics] = useState<HotTopic[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const data = await api.hotlist(10);
      setTopics(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  }

  async function runPipeline() {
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
    load();
  }, []);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Offline Multimodal Agent Workflow</p>
          <h1>东南大学热搜榜 Top10</h1>
        </div>
        <button className="primary-btn" onClick={runPipeline} disabled={running}>
          {running ? "分析中..." : "运行离线分析"}
        </button>
      </div>

      {error && <div className="notice error">{error}</div>}
      {loading && <div className="notice">正在加载热搜榜...</div>}
      {!loading && topics.length === 0 && (
        <div className="empty">
          <h2>暂无热搜数据</h2>
          <p>点击“运行离线分析”，系统会导入 mock 数据并生成榜单。</p>
        </div>
      )}
      <div className="topic-list">
        {topics.map((topic, index) => (
          <HotTopicCard key={topic.topic_id} topic={topic} rank={index + 1} />
        ))}
      </div>
    </section>
  );
}
