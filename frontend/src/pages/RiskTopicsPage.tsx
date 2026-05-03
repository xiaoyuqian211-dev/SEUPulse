import { useEffect, useState } from "react";
import { HotTopicCard } from "../components/HotTopicCard";
import { api } from "../services/api";
import type { HotTopic } from "../types";

export function RiskTopicsPage() {
  const [topics, setTopics] = useState<HotTopic[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .riskTopics()
      .then((data) => setTopics(data.items))
      .catch((err) => setError(err instanceof Error ? err.message : "加载失败"));
  }, []);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Risk Attention</p>
          <h1>风险舆情</h1>
        </div>
      </div>
      {error && <div className="notice error">{error}</div>}
      <div className="panel">
        <h2>建议关注话题</h2>
        <p>按热度和风险等级筛选中高风险话题，优先关注负向集中、服务保障和安全相关内容。</p>
      </div>
      <div className="topic-list">
        {topics.map((topic, index) => (
          <HotTopicCard key={topic.topic_id} topic={topic} rank={index + 1} />
        ))}
      </div>
    </section>
  );
}
