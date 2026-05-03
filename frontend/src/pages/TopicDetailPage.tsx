import { useEffect, useState } from "react";
import { RiskBadge } from "../components/RiskBadge";
import { SentimentBadge } from "../components/SentimentBadge";
import { api, assetUrl } from "../services/api";
import type { TopicDetail } from "../types";

function providerLabel(provider?: string | null) {
  if (provider === "api") return "远程大模型生成";
  if (provider === "mock_fallback") return "API 失败，已使用本地 Mock 兜底";
  return "本地 Mock LLM";
}

export function TopicDetailPage({ topicId }: { topicId: string }) {
  const [topic, setTopic] = useState<TopicDetail | null>(null);
  const [error, setError] = useState("");
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => {
    setImageFailed(false);
    api
      .topicDetail(topicId)
      .then(setTopic)
      .catch((err) => setError(err instanceof Error ? err.message : "加载失败"));
  }, [topicId]);

  if (error) return <div className="notice error">{error}</div>;
  if (!topic) return <div className="notice">正在加载话题详情...</div>;

  const img = assetUrl(topic.representative_image || topic.representative_image_url);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">{topic.category}</p>
          <h1>{topic.topic_name}</h1>
        </div>
        <div className="score large">
          <strong>{topic.heat_score.toFixed(1)}</strong>
          <span>热度</span>
        </div>
      </div>

      <div className="detail-grid">
        <div className="panel">
          <h2>话题摘要</h2>
          <p>{topic.summary}</p>
          <div className="tag-row">
            <RiskBadge level={topic.risk_level} />
            <span className="badge neutral">{topic.note_count} 条关联帖子</span>
          </div>
        </div>
        <div className="visual-panel">
          {img && !imageFailed ? (
            <img src={img} alt={topic.topic_name} onError={() => setImageFailed(true)} />
          ) : (
            <span>{img ? "图片加载失败" : "暂无代表图片"}</span>
          )}
        </div>
      </div>

      <div className="panel">
        <h2>情感分布</h2>
        <div className="metric-grid">
          {Object.entries(topic.sentiment_distribution || {}).map(([name, value]) => (
            <div className="metric" key={name}>
              <span>{name}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="panel">
        <h2>智能体分析建议</h2>
        <div className="insight-grid">
          <div className="wide">
            <h3>话题摘要</h3>
            <p>{topic.summary}</p>
          </div>
          <div>
            <h3>热度原因分析</h3>
            <p>{topic.reason_analysis || "暂无原因分析。"}</p>
          </div>
          <div>
            <h3>风险解释</h3>
            <p>{topic.risk_explanation || "暂无风险解释。"}</p>
          </div>
          <div>
            <h3>建议关注部门</h3>
            <p>{topic.suggested_department || "相关职能部门"}</p>
          </div>
          <div>
            <h3>处置建议</h3>
            <p>{topic.action_suggestion || "建议持续观察该话题走势并及时反馈处理进展。"}</p>
          </div>
        </div>
        <div className="tag-row">
          {(topic.keywords || []).map((keyword) => (
            <span className="badge neutral" key={keyword}>{keyword}</span>
          ))}
          <span className="badge neutral">生成方式：{providerLabel(topic.llm_provider)}</span>
        </div>
      </div>

      <div className="panel">
        <h2>关联帖子</h2>
        <div className="note-list">
          {topic.notes.map((note) => (
            <article className="note-row" key={note.id}>
              <div>
                <h3>{note.title}</h3>
                <p>{note.content}</p>
                {note.analysis && (
                  <div className="tag-row">
                    <SentimentBadge sentiment={note.analysis.sentiment} />
                    <RiskBadge level={note.analysis.risk_level} />
                    <span className="badge neutral">单帖热度 {note.analysis.heat_score.toFixed(1)}</span>
                  </div>
                )}
              </div>
              <div className="note-stats">
                <span>赞 {note.like_count}</span>
                <span>评 {note.comment_count}</span>
                <span>藏 {note.collect_count}</span>
              </div>
            </article>
          ))}
        </div>
      </div>

      <div className="two-column">
        <div className="panel">
          <h2>OCR 提取结果</h2>
          {topic.ocr_texts.length ? topic.ocr_texts.map((text, index) => <p key={index}>{text}</p>) : <p>暂无 OCR 文本。</p>}
        </div>
        <div className="panel">
          <h2>图像理解结果</h2>
          {topic.image_analysis.length ? (
            topic.image_analysis.map((item, index) => (
              <div className="vision-row" key={`${item.image_path}-${index}`}>
                <strong>{item.scene}</strong>
                <p>{item.summary}</p>
                <small>{item.image_type} / {item.event_type}</small>
              </div>
            ))
          ) : (
            <p>暂无图像分析结果。</p>
          )}
        </div>
      </div>
    </section>
  );
}
