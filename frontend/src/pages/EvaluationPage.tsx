import { useEffect, useState } from "react";
import { RiskBadge } from "../components/RiskBadge";
import { api } from "../services/api";
import type { EvaluationRankingTopic, EvaluationSummary } from "../types";

function percent(value: number) {
  return `${Math.round(value * 100)}%`;
}

function methodLabel(method: string) {
  if (method === "tfidf_kmeans") return "TF-IDF 自动聚类";
  if (method === "rule_based") return "规则聚合";
  return "尚未生成";
}

function RankingList({ title, items }: { title: string; items: EvaluationRankingTopic[] }) {
  return (
    <div className="eval-card">
      <h2>{title}</h2>
      <div className="rank-list">
        {items.map((item) => (
          <div className="rank-row" key={`${title}-${item.topic_id}`}>
            <span className="rank-mini">{item.rank}</span>
            <div>
              <strong>{item.topic_name}</strong>
              <small>{item.note_count} 条帖子 / 分数 {item.score.toFixed(1)}</small>
            </div>
            <RiskBadge level={item.risk_level} />
          </div>
        ))}
      </div>
    </div>
  );
}

export function EvaluationPage() {
  const [data, setData] = useState<EvaluationSummary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .evaluationSummary()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "加载失败"));
  }, []);

  if (error) return <div className="notice error">{error}</div>;
  if (!data) return <div className="notice">正在加载实验评估结果...</div>;

  const ranking = data.ranking_comparison;
  const multimodal = data.multimodal_gain;
  const clustering = data.clustering_stats;
  const sentiment = data.sentiment_risk_stats;

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Experiment Evaluation</p>
          <h1>实验评估与对比分析</h1>
        </div>
      </div>

      <div className="eval-card summary-card">
        <h2>总体评估摘要</h2>
        <p className="lead">{data.summary}</p>
      </div>

      <div className="comparison-board">
        <RankingList title="仅按互动量排序" items={ranking.baseline_top_topics} />
        <RankingList title="综合热度排序" items={ranking.proposed_top_topics} />
      </div>

      <div className="evaluation-grid">
        <div className="eval-card">
          <h2>排序重合度</h2>
          <div className="metric-row">
            <span>Overlap@5</span>
            <strong>{percent(ranking.overlap_at_5)}</strong>
          </div>
          <div className="progress-bar"><span style={{ width: percent(ranking.overlap_at_5) }} /></div>
          <div className="metric-row">
            <span>Overlap@10</span>
            <strong>{percent(ranking.overlap_at_10)}</strong>
          </div>
          <div className="progress-bar"><span style={{ width: percent(ranking.overlap_at_10) }} /></div>
        </div>
        <div className="eval-card">
          <h2>排名变化</h2>
          {ranking.rank_shift_items.slice(0, 5).map((item) => (
            <div className="shift-item" key={item.topic_name}>
              <strong>{item.topic_name}</strong>
              <span>{item.baseline_rank} → {item.proposed_rank}（{item.shift > 0 ? "上升" : "下降"} {Math.abs(item.shift)} 位）</span>
              <p>{item.reason}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="evaluation-grid">
        <div className="eval-card">
          <h2>多模态增益分析</h2>
          <div className="metric-row"><span>平均多模态增益</span><strong>{multimodal.average_multimodal_gain.toFixed(2)}</strong></div>
          <div className="metric-row"><span>有图片证据的话题数</span><strong>{multimodal.topics_with_image_evidence_count}</strong></div>
          <div className="metric-row"><span>有 OCR 证据的话题数</span><strong>{multimodal.topics_with_ocr_evidence_count}</strong></div>
        </div>
        <div className="eval-card">
          <h2>增强明显的话题</h2>
          {multimodal.boost_topics.slice(0, 5).map((topic) => (
            <div className="shift-item" key={topic.topic_name}>
              <strong>{topic.topic_name}</strong>
              <span>增益 {topic.gain.toFixed(2)} / {topic.no_multimodal_score.toFixed(1)} → {topic.multimodal_score.toFixed(1)}</span>
              <p>{topic.reason}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="evaluation-grid">
        <div className="eval-card">
          <h2>聚类统计</h2>
          <span className="method-tag">{methodLabel(clustering.cluster_method)}</span>
          <div className="metric-row"><span>热点数量</span><strong>{clustering.topic_count}</strong></div>
          <div className="metric-row"><span>平均帖子数</span><strong>{clustering.average_notes_per_topic.toFixed(1)}</strong></div>
          <div className="metric-row"><span>最大热点</span><strong>{clustering.largest_topic?.topic_name || "-"}</strong></div>
          <div className="metric-row"><span>最小热点</span><strong>{clustering.smallest_topic?.topic_name || "-"}</strong></div>
        </div>
        <div className="eval-card">
          <h2>话题分布</h2>
          {clustering.topic_distribution.map((topic) => (
            <div className="metric-row" key={topic.topic_name}>
              <span>{topic.topic_name}</span>
              <strong>{topic.note_count}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="eval-card">
        <h2>情感与风险统计</h2>
        <div className="evaluation-grid compact">
          <div className="metric-row"><span>正向帖子</span><strong>{sentiment.positive_count}</strong></div>
          <div className="metric-row"><span>中性帖子</span><strong>{sentiment.neutral_count}</strong></div>
          <div className="metric-row"><span>负向帖子</span><strong>{sentiment.negative_count}</strong></div>
          <div className="metric-row"><span>高风险话题</span><strong>{sentiment.high_risk_topic_count}</strong></div>
          <div className="metric-row"><span>中风险话题</span><strong>{sentiment.medium_risk_topic_count}</strong></div>
          <div className="metric-row"><span>低风险话题</span><strong>{sentiment.low_risk_topic_count}</strong></div>
          <div className="metric-row"><span>负向帖子比例</span><strong>{percent(sentiment.negative_topic_ratio)}</strong></div>
        </div>
      </div>
    </section>
  );
}
