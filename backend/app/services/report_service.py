from datetime import datetime

from sqlalchemy.orm import Session

from app.models.hot_topic import HotTopic
from app.models.note import Note
from app.services.llm_service import MockLLMService, get_llm_service


class ReportGenerationAgent:
    agent_name = "Report Generation Agent"

    def __init__(self) -> None:
        self.llm = get_llm_service()
        self.llm_provider = self.llm.provider
        self.last_provider = self.llm_provider
        self.last_fallback_count = 0

    def enrich_topics(self, db: Session, topics: list[HotTopic]) -> int:
        success_count = 0
        fallback_llm = MockLLMService()
        used_providers: set[str] = set()

        for topic in topics:
            notes = self._related_notes(db, topic)
            analyses = [note.analysis for note in notes if note.analysis]
            try:
                insight = self.llm.generate_topic_insight(topic, notes, analyses)
            except Exception as exc:
                if self.llm.provider == "api":
                    raise RuntimeError(f"远程大模型生成热点分析失败: {exc}") from exc
                insight = fallback_llm.generate_topic_insight(topic, notes, analyses)
                insight["llm_provider"] = "mock_fallback"
            used_providers.add(str(insight.get("llm_provider", self.llm_provider)))

            topic.summary = insight.get("summary", topic.summary) or topic.summary
            topic.reason_analysis = insight.get("reason_analysis", "") or ""
            topic.risk_explanation = insight.get("risk_explanation", "") or ""
            topic.suggested_department = insight.get("suggested_department", "") or ""
            topic.action_suggestion = insight.get("action_suggestion", "") or ""
            topic.keywords = insight.get("keywords", []) or []
            topic.llm_provider = insight.get("llm_provider", self.llm_provider) or self.llm_provider
            success_count += 1

        db.commit()
        self.last_fallback_count = int(getattr(self.llm, "fallback_count", 0))
        if "mock_fallback" in used_providers:
            self.last_provider = "mock_fallback"
        elif used_providers == {"api"}:
            self.last_provider = "api"
        else:
            self.last_provider = "mock"
        return success_count

    def generate(self, topics: list[HotTopic]) -> dict[str, object]:
        today = datetime.now().strftime("%Y-%m-%d")
        ranked = sorted(topics, key=lambda item: item.heat_score or 0, reverse=True)
        top_topics = ranked[:5]
        risk_topics = [topic for topic in ranked if topic.risk_level in {"medium", "high"}][:5]

        if not ranked:
            daily = self._daily_summary_with_llm([])
            return {
                "date": today,
                "summary": daily["overview"],
                "overall_trend": daily["overview"],
                "high_heat_topics": [],
                "risk_overview": daily["risk_summary"],
                "action_suggestions": [daily["action_suggestions"]],
                "highlights": [],
                "risk_focus": [],
                "llm_provider": daily["llm_provider"],
            }

        high_heat_topics = [
            f"{idx}. {topic.topic_name}：热度 {topic.heat_score:.1f}，覆盖 {topic.note_count} 条帖子，建议关注部门为{topic.suggested_department or '相关职能部门'}。"
            for idx, topic in enumerate(top_topics, start=1)
        ]
        risk_focus = [
            f"{topic.topic_name}（{self._risk_label(topic.risk_level)}）：{topic.risk_explanation or topic.summary[:90]}"
            for topic in risk_topics
        ]
        action_suggestions = [
            f"{topic.topic_name}：{topic.action_suggestion}"
            for topic in top_topics
            if topic.action_suggestion
        ][:5]

        top_names = "、".join(topic.topic_name for topic in top_topics[:3])
        risk_names = "、".join(topic.topic_name for topic in risk_topics[:3]) if risk_topics else "暂无明显中高风险话题"
        dominant_categories = self._dominant_categories(ranked)
        daily = self._daily_summary_with_llm(
            ranked,
            {
                "topic_count": len(ranked),
                "top_topics": top_names,
                "risk_topics": risk_names,
                "dominant_categories": dominant_categories,
            },
        )

        return {
            "date": today,
            "summary": f"{today} 共识别 {len(ranked)} 个校园热点。{daily['overview']}",
            "overall_trend": daily["overview"],
            "high_heat_topics": high_heat_topics,
            "risk_overview": daily["risk_summary"],
            "action_suggestions": action_suggestions,
            "top_topics_summary": daily["top_topics_summary"],
            "daily_action_suggestion": daily["action_suggestions"],
            "highlights": high_heat_topics,
            "risk_focus": risk_focus,
            "llm_provider": daily["llm_provider"],
        }

    def _daily_summary_with_llm(self, topics: list[HotTopic], stats: dict[str, object] | None = None) -> dict[str, str]:
        try:
            daily = self.llm.generate_daily_summary(topics, stats)
        except Exception as exc:
            if self.llm.provider == "api":
                raise RuntimeError(f"远程大模型生成日报失败: {exc}") from exc
            daily = MockLLMService().generate_daily_summary(topics, stats)
            daily["llm_provider"] = "mock_fallback"
        if daily.get("llm_provider") == "mock_fallback":
            self.last_provider = "mock_fallback"
        elif daily.get("llm_provider") == "api" and self.last_provider != "mock_fallback":
            self.last_provider = "api"
        return {
            "overview": str(daily.get("overview") or "暂无总体态势。"),
            "top_topics_summary": str(daily.get("top_topics_summary") or "暂无高热话题概括。"),
            "risk_summary": str(daily.get("risk_summary") or "暂无风险关注概括。"),
            "action_suggestions": str(daily.get("action_suggestions") or "暂无总体建议。"),
            "llm_provider": str(daily.get("llm_provider") or self.last_provider),
        }

    def _related_notes(self, db: Session, topic: HotTopic) -> list[Note]:
        if not topic.note_ids:
            return []
        notes = db.query(Note).filter(Note.id.in_(topic.note_ids)).all()
        order = {note_id: index for index, note_id in enumerate(topic.note_ids)}
        return sorted(notes, key=lambda note: order.get(note.id, 9999))

    def _risk_label(self, risk_level: str | None) -> str:
        return {"low": "低风险", "medium": "中风险", "high": "高风险"}.get(risk_level or "low", "低风险")

    def _dominant_categories(self, topics: list[HotTopic]) -> str:
        categories: dict[str, int] = {}
        for topic in topics:
            categories[topic.category or "校园综合"] = categories.get(topic.category or "校园综合", 0) + 1
        ranked = sorted(categories.items(), key=lambda item: item[1], reverse=True)
        return "、".join(category for category, _ in ranked[:3])
