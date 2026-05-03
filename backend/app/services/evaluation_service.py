from statistics import mean
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import NoteAnalysis
from app.models.hot_topic import HotTopic
from app.models.note import Note
from app.models.pipeline_log import PipelineLog


class EvaluationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build_summary(self) -> dict[str, Any]:
        topics = self.db.query(HotTopic).order_by(HotTopic.heat_score.desc()).all()
        analyses = self.db.query(NoteAnalysis).all()

        if not topics or not analyses:
            return self._empty_result()

        ranking_comparison = self._ranking_comparison(topics)
        multimodal_gain = self._multimodal_gain(topics)
        clustering_stats = self._clustering_stats(topics)
        sentiment_risk_stats = self._sentiment_risk_stats(analyses, topics)
        summary = self._summary_text(
            note_count=len(analyses),
            topic_count=len(topics),
            ranking_comparison=ranking_comparison,
            multimodal_gain=multimodal_gain,
            clustering_stats=clustering_stats,
            sentiment_risk_stats=sentiment_risk_stats,
        )

        return {
            "summary": summary,
            "ranking_comparison": ranking_comparison,
            "multimodal_gain": multimodal_gain,
            "clustering_stats": clustering_stats,
            "sentiment_risk_stats": sentiment_risk_stats,
        }

    def _empty_result(self) -> dict[str, Any]:
        return {
            "summary": "暂无评估结果，请先运行离线分析。",
            "ranking_comparison": {
                "baseline_top_topics": [],
                "proposed_top_topics": [],
                "overlap_at_5": 0,
                "overlap_at_10": 0,
                "rank_shift_items": [],
            },
            "multimodal_gain": {
                "average_multimodal_gain": 0,
                "topics_with_image_evidence_count": 0,
                "topics_with_ocr_evidence_count": 0,
                "boost_topics": [],
            },
            "clustering_stats": {
                "cluster_method": "unknown",
                "topic_count": 0,
                "average_notes_per_topic": 0,
                "largest_topic": None,
                "smallest_topic": None,
                "topic_distribution": [],
            },
            "sentiment_risk_stats": {
                "total_notes": 0,
                "positive_count": 0,
                "neutral_count": 0,
                "negative_count": 0,
                "high_risk_topic_count": 0,
                "medium_risk_topic_count": 0,
                "low_risk_topic_count": 0,
                "negative_topic_ratio": 0,
            },
        }

    def _ranking_comparison(self, topics: list[HotTopic]) -> dict[str, Any]:
        baseline_ranked = sorted(topics, key=self._baseline_interaction_score, reverse=True)
        proposed_ranked = sorted(topics, key=lambda topic: topic.heat_score or 0, reverse=True)
        baseline_ranks = {topic.id: index for index, topic in enumerate(baseline_ranked, start=1)}
        proposed_ranks = {topic.id: index for index, topic in enumerate(proposed_ranked, start=1)}

        rank_shift_items = []
        for topic in topics:
            baseline_rank = baseline_ranks[topic.id]
            proposed_rank = proposed_ranks[topic.id]
            shift = baseline_rank - proposed_rank
            if shift == 0:
                continue
            rank_shift_items.append(
                {
                    "topic_name": topic.topic_name,
                    "baseline_rank": baseline_rank,
                    "proposed_rank": proposed_rank,
                    "shift": shift,
                    "reason": self._rank_shift_reason(topic, shift),
                }
            )
        rank_shift_items.sort(key=lambda item: abs(item["shift"]), reverse=True)

        return {
            "baseline_top_topics": [
                self._ranking_item(topic, index, self._baseline_interaction_score(topic))
                for index, topic in enumerate(baseline_ranked[:10], start=1)
            ],
            "proposed_top_topics": [
                self._ranking_item(topic, index, float(topic.heat_score or 0))
                for index, topic in enumerate(proposed_ranked[:10], start=1)
            ],
            "overlap_at_5": self._overlap_at_k(baseline_ranked, proposed_ranked, 5),
            "overlap_at_10": self._overlap_at_k(baseline_ranked, proposed_ranked, 10),
            "rank_shift_items": rank_shift_items[:8],
        }

    def _ranking_item(self, topic: HotTopic, rank: int, score: float) -> dict[str, Any]:
        return {
            "rank": rank,
            "topic_id": topic.topic_id,
            "topic_name": topic.topic_name,
            "score": round(score, 2),
            "risk_level": topic.risk_level,
            "note_count": topic.note_count,
        }

    def _baseline_interaction_score(self, topic: HotTopic) -> float:
        notes = self._topic_notes(topic)
        return float(sum((note.like_count or 0) + 2 * (note.comment_count or 0) + (note.collect_count or 0) for note in notes))

    def _overlap_at_k(self, baseline: list[HotTopic], proposed: list[HotTopic], k: int) -> float:
        denominator = min(k, len(baseline), len(proposed))
        if denominator == 0:
            return 0
        baseline_ids = {topic.id for topic in baseline[:k]}
        proposed_ids = {topic.id for topic in proposed[:k]}
        return round(len(baseline_ids & proposed_ids) / denominator, 2)

    def _rank_shift_reason(self, topic: HotTopic, shift: int) -> str:
        distribution = topic.sentiment_distribution or {}
        negative_count = int(distribution.get("negative", 0) or 0)
        if shift > 0:
            if topic.risk_level in {"medium", "high"} or negative_count:
                return "虽然互动量不是最高，但负面情绪和风险权重较高，因此综合排序上升。"
            if self._topic_has_multimodal_evidence(topic):
                return "该话题包含图片、OCR 或图像理解证据，多模态增益提高了综合热度。"
            return "语义重要性和时间新鲜度提升了该话题的综合排名。"
        return "该话题互动量较高，但语义重要性、风险权重或多模态证据相对较弱，因此综合排序下降。"

    def _multimodal_gain(self, topics: list[HotTopic]) -> dict[str, Any]:
        boost_topics = []
        gains = []
        image_count = 0
        ocr_count = 0
        multimodal_weight = settings.RANKING_WEIGHTS.get("multimodal", 0.10)

        for topic in topics:
            notes = self._topic_notes(topic)
            analyses = [note.analysis for note in notes if note.analysis]
            if not analyses:
                continue

            avg_multimodal = mean(float(analysis.multimodal_score or 0) for analysis in analyses)
            gain = avg_multimodal * multimodal_weight
            gains.append(gain)
            has_image = any(note.images for note in notes)
            has_ocr = any((analysis.ocr_text or "").strip() for analysis in analyses)
            if has_image:
                image_count += 1
            if has_ocr:
                ocr_count += 1
            if gain > 0:
                boost_topics.append(
                    {
                        "topic_name": topic.topic_name,
                        "gain": round(gain, 2),
                        "no_multimodal_score": round(max((topic.heat_score or 0) - gain, 0), 2),
                        "multimodal_score": round(topic.heat_score or 0, 2),
                        "reason": "该话题包含图片证据或 OCR 提取文本，因此多模态证据增强了其可信度和事件完整性。",
                    }
                )

        boost_topics.sort(key=lambda item: item["gain"], reverse=True)
        return {
            "average_multimodal_gain": round(mean(gains), 2) if gains else 0,
            "topics_with_image_evidence_count": image_count,
            "topics_with_ocr_evidence_count": ocr_count,
            "boost_topics": boost_topics[:8],
        }

    def _topic_has_multimodal_evidence(self, topic: HotTopic) -> bool:
        notes = self._topic_notes(topic)
        return any(note.images or (note.analysis and (note.analysis.ocr_text or note.analysis.image_summary)) for note in notes)

    def _clustering_stats(self, topics: list[HotTopic]) -> dict[str, Any]:
        distribution = [
            {"topic_name": topic.topic_name, "note_count": topic.note_count}
            for topic in sorted(topics, key=lambda item: item.note_count or 0, reverse=True)
        ]
        largest = distribution[0] if distribution else None
        smallest = distribution[-1] if distribution else None
        return {
            "cluster_method": self._latest_cluster_method(),
            "topic_count": len(topics),
            "average_notes_per_topic": round(mean(topic.note_count or 0 for topic in topics), 2) if topics else 0,
            "largest_topic": largest,
            "smallest_topic": smallest,
            "topic_distribution": distribution,
        }

    def _latest_cluster_method(self) -> str:
        log = (
            self.db.query(PipelineLog)
            .filter(PipelineLog.stage == "topic_mining", PipelineLog.status == "success")
            .order_by(PipelineLog.id.desc())
            .first()
        )
        if not log:
            return "unknown"
        message = log.message or ""
        if "TF-IDF" in message:
            return "tfidf_kmeans"
        if "规则" in message or "回退" in message:
            return "rule_based"
        return "unknown"

    def _sentiment_risk_stats(self, analyses: list[NoteAnalysis], topics: list[HotTopic]) -> dict[str, Any]:
        sentiments = {
            "positive": sum(1 for analysis in analyses if analysis.sentiment == "positive"),
            "neutral": sum(1 for analysis in analyses if analysis.sentiment == "neutral"),
            "negative": sum(1 for analysis in analyses if analysis.sentiment == "negative"),
        }
        total_notes = len(analyses)
        return {
            "total_notes": total_notes,
            "positive_count": sentiments["positive"],
            "neutral_count": sentiments["neutral"],
            "negative_count": sentiments["negative"],
            "high_risk_topic_count": sum(1 for topic in topics if topic.risk_level == "high"),
            "medium_risk_topic_count": sum(1 for topic in topics if topic.risk_level == "medium"),
            "low_risk_topic_count": sum(1 for topic in topics if topic.risk_level == "low"),
            "negative_topic_ratio": round(sentiments["negative"] / total_notes, 2) if total_notes else 0,
        }

    def _summary_text(
        self,
        note_count: int,
        topic_count: int,
        ranking_comparison: dict[str, Any],
        multimodal_gain: dict[str, Any],
        clustering_stats: dict[str, Any],
        sentiment_risk_stats: dict[str, Any],
    ) -> str:
        shifted = ranking_comparison.get("rank_shift_items", [])
        shifted_text = shifted[0]["topic_name"] if shifted else "公共治理价值较高的话题"
        cluster_label = {
            "tfidf_kmeans": "TF-IDF + KMeans 自动聚类",
            "rule_based": "规则主题聚合",
        }.get(clustering_stats.get("cluster_method"), "当前聚类策略")
        return (
            f"本次离线评估共分析 {note_count} 条校园图文帖子，聚合生成 {topic_count} 个热点话题。"
            f"与仅按互动量排序相比，综合热度排序能够让{shifted_text}等具有语义重要性、负面情绪或风险信号的话题获得更合理的排名。"
            f"多模态模块覆盖 {multimodal_gain.get('topics_with_image_evidence_count', 0)} 个含图片证据的话题，"
            f"其中 {multimodal_gain.get('topics_with_ocr_evidence_count', 0)} 个话题包含 OCR 文本证据，平均多模态增益为 {multimodal_gain.get('average_multimodal_gain', 0)}。"
            f"主题挖掘当前采用{cluster_label}，情感风险统计显示负向帖子占比为 {sentiment_risk_stats.get('negative_topic_ratio', 0)}，"
            f"说明系统不只是点赞排行榜，而是在互动、语义、多模态证据和风险关注之间进行综合研判。"
        )

    def _topic_notes(self, topic: HotTopic) -> list[Note]:
        note_ids = topic.note_ids or []
        if not note_ids:
            return []
        notes = self.db.query(Note).filter(Note.id.in_(note_ids)).all()
        order = {note_id: index for index, note_id in enumerate(note_ids)}
        return sorted(notes, key=lambda note: order.get(note.id, 9999))
