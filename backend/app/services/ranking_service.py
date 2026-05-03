import math
from datetime import datetime
from typing import Any

from app.core.config import settings
from app.models.analysis import NoteAnalysis
from app.models.note import Note


class RankingAgent:
    agent_name = "Ranking Agent"

    risk_scores = {"low": 20.0, "medium": 62.0, "high": 92.0}

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or settings.RANKING_WEIGHTS

    def interaction_score(self, note: Note) -> float:
        raw = note.like_count + note.comment_count * 3 + note.collect_count * 2
        return min(math.log1p(raw) / math.log1p(1200) * 100, 100.0)

    def freshness_score(self, note: Note, reference_time: datetime | None) -> float:
        if not note.publish_time or not reference_time:
            return 50.0
        hours = max((reference_time - note.publish_time).total_seconds() / 3600, 0)
        return max(100 * math.exp(-hours / 48), 8.0)

    def risk_attention_score(self, analysis: NoteAnalysis) -> float:
        base = self.risk_scores.get(analysis.risk_level or "low", 20.0)
        if analysis.sentiment == "negative":
            base += 8
        return min(base, 100.0)

    def score_note(self, note: Note, analysis: NoteAnalysis, reference_time: datetime | None) -> float:
        e_score = self.interaction_score(note)
        t_score = self.freshness_score(note, reference_time)
        s_score = float(analysis.importance_score or 0)
        r_score = self.risk_attention_score(analysis)
        m_score = float(analysis.multimodal_score or 0)
        score = (
            self.weights["interaction"] * e_score
            + self.weights["freshness"] * t_score
            + self.weights["semantic"] * s_score
            + self.weights["risk"] * r_score
            + self.weights["multimodal"] * m_score
        )
        return round(min(score, 100.0), 2)

    def score_cluster(self, cluster: dict[str, Any]) -> float:
        note_scores = sorted(cluster.get("note_scores", []), reverse=True)
        if not note_scores:
            return 0.0
        top_avg = sum(note_scores[:3]) / min(len(note_scores), 3)
        max_score = note_scores[0]
        count_bonus = min(cluster.get("note_count", 0) * 6, 24)
        risk_bonus = {"low": 0, "medium": 5, "high": 9}.get(cluster.get("risk_level"), 0)
        return round(min(top_avg * 0.68 + max_score * 0.20 + count_bonus + risk_bonus, 100.0), 2)

    def rank_clusters(self, clusters: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for cluster in clusters:
            cluster["heat_score"] = self.score_cluster(cluster)
        return sorted(clusters, key=lambda item: item["heat_score"], reverse=True)
