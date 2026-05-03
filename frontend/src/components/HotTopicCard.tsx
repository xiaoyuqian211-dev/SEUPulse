import { useState } from "react";
import { assetUrl } from "../services/api";
import type { HotTopic } from "../types";
import { RiskBadge } from "./RiskBadge";

export function HotTopicCard({ topic, rank }: { topic: HotTopic; rank: number }) {
  const [imageFailed, setImageFailed] = useState(false);
  const img = assetUrl(topic.representative_image || topic.representative_image_url);
  const dominantSentiment = Object.entries(topic.sentiment_distribution || {}).sort((a, b) => b[1] - a[1])[0]?.[0] || "neutral";

  return (
    <a className="topic-card" href={`#/topics/${topic.topic_id}`}>
      <div className="rank">{rank}</div>
      <div className="thumb">
        {img && !imageFailed ? (
          <img src={img} alt={topic.topic_name} onError={() => setImageFailed(true)} />
        ) : (
          <span>{img ? "加载失败" : "暂无图片"}</span>
        )}
      </div>
      <div className="topic-main">
        <div className="topic-title-row">
          <h2>{topic.topic_name}</h2>
          <RiskBadge level={topic.risk_level} />
        </div>
        <p>{topic.summary}</p>
        <div className="insight-row">
          {topic.suggested_department && <span>建议关注：{topic.suggested_department}</span>}
          {topic.keywords?.length ? <span>关键词：{topic.keywords.slice(0, 4).join("、")}</span> : null}
        </div>
        {topic.action_suggestion && <p className="action-preview">建议：{topic.action_suggestion}</p>}
        <div className="meta-row">
          <span>{topic.category}</span>
          <span>情感：{dominantSentiment}</span>
          <span>{topic.note_count} 条帖子</span>
        </div>
      </div>
      <div className="score">
        <strong>{topic.heat_score.toFixed(1)}</strong>
        <span>热度</span>
      </div>
    </a>
  );
}
