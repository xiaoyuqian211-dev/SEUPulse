import { useEffect, useMemo, useState } from "react";
import { RiskBadge } from "../components/RiskBadge";
import { SentimentBadge } from "../components/SentimentBadge";
import { api, assetUrl } from "../services/api";
import type { Note } from "../types";

const pageSize = 10;

function formatDate(value?: string | null) {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

export function NotesPage() {
  const [notes, setNotes] = useState<Note[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const totalPages = useMemo(() => Math.max(Math.ceil(total / pageSize), 1), [total]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");

    api
      .notes(page, pageSize)
      .then((data) => {
        if (!cancelled) {
          setNotes(data.items);
          setTotal(data.total);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "加载失败");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [page]);

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">Offline Notes Library</p>
          <h1>离线帖子库与多模态分析结果</h1>
        </div>
        <div className="pagination compact">
          <button onClick={() => setPage((current) => Math.max(current - 1, 1))} disabled={page <= 1 || loading}>
            上一页
          </button>
          <span>
            {page} / {totalPages}
          </span>
          <button onClick={() => setPage((current) => Math.min(current + 1, totalPages))} disabled={page >= totalPages || loading}>
            下一页
          </button>
        </div>
      </div>

      {error && <div className="notice error">{error}</div>}
      {loading && <div className="notice">正在加载帖子库...</div>}
      {!loading && notes.length === 0 && <div className="notice">暂无离线帖子数据。</div>}

      <div className="notes-library">
        {notes.map((note) => {
          const analysis = note.analysis;
          const imagePaths = note.images?.length ? note.images : note.image_urls || [];
          const images = imagePaths.map(assetUrl).filter(Boolean) as string[];

          return (
            <article className="note-card" key={note.id}>
              <div className="note-card-head">
                <div>
                  <h2>{note.title}</h2>
                  <div className="note-meta">
                    <span>{formatDate(note.publish_time)}</span>
                    <span>{note.platform}</span>
                    <span>Note ID: {note.note_id}</span>
                  </div>
                </div>
                <div className="note-actions">
                  <span>赞 {note.like_count}</span>
                  <span>评 {note.comment_count}</span>
                  <span>藏 {note.collect_count}</span>
                </div>
              </div>

              <p className="note-content">{note.content || "暂无正文"}</p>

              {note.comments?.length > 0 && (
                <div className="comment-strip">
                  {note.comments.slice(0, 3).map((comment, index) => (
                    <span key={`${note.id}-${index}`}>{comment}</span>
                  ))}
                </div>
              )}

              <div className="note-images">
                {images.length ? (
                  images.map((url, index) => (
                    <img
                      key={`${note.id}-${url}-${index}`}
                      src={url}
                      alt={`${note.title} 图片 ${index + 1}`}
                      onError={(event) => {
                        event.currentTarget.style.display = "none";
                      }}
                    />
                  ))
                ) : (
                  <span>无图片</span>
                )}
              </div>

              {!analysis ? (
                <div className="notice inline">尚未分析，请先在热搜榜页运行离线分析</div>
              ) : (
                <div className="analysis-block">
                  <div className="tag-row">
                    <span className="badge neutral">{analysis.topic}</span>
                    <SentimentBadge sentiment={analysis.sentiment} />
                    <RiskBadge level={analysis.risk_level} />
                    <span className="badge neutral">{analysis.campus_related ? "校园相关" : "非校园相关"}</span>
                  </div>

                  <div className="analysis-grid">
                    <div className="score-chip">
                      <span>重要性</span>
                      <strong>{analysis.importance_score.toFixed(1)}</strong>
                    </div>
                    <div className="score-chip">
                      <span>多模态</span>
                      <strong>{analysis.multimodal_score.toFixed(1)}</strong>
                    </div>
                    <div className="score-chip">
                      <span>热度</span>
                      <strong>{analysis.heat_score.toFixed(1)}</strong>
                    </div>
                  </div>

                  <div className="analysis-grid text-grid">
                    <div>
                      <h3>OCR 识别结果</h3>
                      <p>{analysis.ocr_text || "暂无 OCR 文本"}</p>
                    </div>
                    <div>
                      <h3>图像理解摘要</h3>
                      <p>{analysis.image_summary || "暂无图像理解摘要"}</p>
                    </div>
                    <div className="wide">
                      <h3>简要摘要</h3>
                      <p>{analysis.summary || "暂无摘要"}</p>
                    </div>
                  </div>
                </div>
              )}
            </article>
          );
        })}
      </div>

      <div className="pagination">
        <button onClick={() => setPage((current) => Math.max(current - 1, 1))} disabled={page <= 1 || loading}>
          上一页
        </button>
        <span>
          第 {page} 页，共 {totalPages} 页，合计 {total} 条
        </span>
        <button onClick={() => setPage((current) => Math.min(current + 1, totalPages))} disabled={page >= totalPages || loading}>
          下一页
        </button>
      </div>
    </section>
  );
}
