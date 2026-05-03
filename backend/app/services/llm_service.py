from abc import ABC, abstractmethod
from collections import Counter
import json
import re
from typing import Any

from app.core.config import settings


def truncate_text(text: str | None, max_length: int = 300) -> str:
    if not text:
        return ""
    clean = " ".join(str(text).split())
    return clean[:max_length]


class LLMService(ABC):
    provider = "base"

    @abstractmethod
    def generate_topic_insight(self, topic, related_notes: list, analyses: list) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def generate_daily_summary(self, hot_topics: list, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        raise NotImplementedError


class MockLLMService(LLMService):
    provider = "mock"

    department_map = {
        "食堂": "后勤服务中心 / 食堂管理部门",
        "宿舍": "宿舍管理部门 / 后勤维修",
        "图书馆": "图书馆管理部门",
        "教务": "教务处",
        "校车/交通": "校园交通服务部门",
        "校园活动": "团委 / 学生组织",
        "体育馆": "体育场馆管理部门",
        "后勤服务": "后勤服务中心",
        "讲座/比赛/通知": "相关主办单位 / 学院",
        "校园风景": "宣传部门 / 学生社区",
        "校园综合": "学生事务与相关职能部门",
    }

    action_map = {
        "食堂": "建议关注高峰期排队情况，结合窗口开放、动线引导和套餐供应节奏进行优化，并及时回应学生集中反馈。",
        "宿舍": "建议梳理宿舍设施报修链路，明确响应时限，对高频故障楼栋做集中排查并同步处理进展。",
        "图书馆": "建议同步座位预约、楼层开放和临时闭馆信息，必要时增加考试周自习空间与现场引导。",
        "教务": "建议及时发布系统状态和补救安排，对选课、考试、成绩等高影响事项给出清晰时间表。",
        "校车/交通": "建议复核跨校区班次和高峰站点客流，必要时增加临时班次并在站点和线上同步通知。",
        "校园活动": "建议主办方完善报名、现场秩序和信息发布，提升活动参与体验并保留反馈入口。",
        "体育馆": "建议优化热门场地预约规则，增加候补机制，公开高峰时段使用情况。",
        "后勤服务": "建议优先处理涉及停水、停电、维修和生活保障的高频问题，并通过统一渠道发布处理进度。",
        "讲座/比赛/通知": "建议主办单位明确报名截止、地点和参与方式，减少信息分散带来的遗漏。",
        "校园风景": "建议用于校园正向传播，同时关注人流集中点的秩序维护和环境保护。",
        "校园综合": "建议归口相关职能部门研判，先处理互动高、负向集中和风险等级较高的问题。",
    }

    keyword_pool = [
        "排队", "窗口", "梅园", "桃园", "食堂", "宿舍", "报修", "热水", "空调",
        "图书馆", "座位", "预约", "闭馆", "自习", "教务", "选课", "考试", "成绩",
        "校车", "班次", "九龙湖", "四牌楼", "丁家桥", "后勤", "维修", "停水", "停电",
        "活动", "报名", "讲座", "比赛", "体育馆", "场地", "风景", "晚霞", "通知",
    ]

    def generate_topic_insight(self, topic, related_notes: list, analyses: list) -> dict[str, Any]:
        category = topic.category or "校园综合"
        keywords = self._keywords(topic, related_notes, analyses)
        sentiment_label = self._sentiment_label(topic.sentiment_distribution or {})
        risk_label = {"low": "低风险", "medium": "中风险", "high": "高风险"}.get(topic.risk_level, "低风险")
        department = self.department_map.get(category, self.department_map["校园综合"])
        action = self.action_map.get(category, self.action_map["校园综合"])
        representative = self._representative_content(related_notes, analyses)
        reason = self._reason_analysis(topic, keywords, sentiment_label, related_notes)
        risk = self._risk_explanation(topic.risk_level, category, sentiment_label, keywords)
        keyword_text = "、".join(keywords[:5]) if keywords else category
        summary = (
            f"该热点聚合了 {topic.note_count} 条与{category}相关的校园讨论，核心关注点集中在{keyword_text}。"
            f"从互动和内容看，学生讨论并不只停留在单条吐槽或提醒，而是围绕具体场景形成了连续反馈。"
            f"当前整体情感{sentiment_label}，风险等级为{risk_label}。代表性内容包括{representative}，"
            f"建议由{department}持续关注并及时反馈处理进展。"
        )
        return {
            "summary": summary,
            "reason_analysis": reason,
            "risk_explanation": risk,
            "suggested_department": department,
            "action_suggestion": action,
            "keywords": keywords,
            "llm_provider": self.provider,
        }

    def generate_daily_summary(self, hot_topics: list, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        ranked = sorted(hot_topics, key=lambda item: item.heat_score or 0, reverse=True)
        risk_topics = [topic for topic in ranked if topic.risk_level in {"medium", "high"}]
        if not ranked:
            return {
                "overview": "暂无热点数据。请先运行离线智能体流水线。",
                "top_topics_summary": "暂无高热话题。",
                "risk_summary": "暂无风险话题。",
                "action_suggestions": "建议先运行离线分析流程，再查看日报摘要。",
                "llm_provider": self.provider,
            }
        top_names = "、".join(topic.topic_name for topic in ranked[:3])
        risk_names = "、".join(topic.topic_name for topic in risk_topics[:3]) if risk_topics else "暂无明显中高风险话题"
        return {
            "overview": f"今日共识别 {len(ranked)} 个校园热点，讨论主要集中在{top_names}等方向。",
            "top_topics_summary": f"高热话题中，“{ranked[0].topic_name}”排名靠前，覆盖 {ranked[0].note_count} 条关联帖子，反映出学生对相关校园服务或信息变化的持续关注。",
            "risk_summary": f"风险关注主要集中在{risk_names}，需要结合互动量、负面情绪和线下影响范围持续观察。",
            "action_suggestions": "建议相关部门优先回应中高风险话题，公开处理进展，并对高频问题形成可复用的服务改进机制。",
            "llm_provider": self.provider,
        }

    def _keywords(self, topic, related_notes: list, analyses: list) -> list[str]:
        text = " ".join(
            [
                getattr(topic, "topic_name", "") or "",
                getattr(topic, "summary", "") or "",
                " ".join(note.title or "" for note in related_notes),
                " ".join(note.content or "" for note in related_notes),
                " ".join((analysis.fused_text or "") for analysis in analyses),
            ]
        )
        counted = [(word, text.count(word)) for word in self.keyword_pool if text.count(word) > 0]
        counted.sort(key=lambda item: item[1], reverse=True)
        keywords = [word for word, _ in counted[:8]]
        if len(keywords) < 4:
            for token in re.findall(r"[\u4e00-\u9fa5A-Za-z0-9]{2,8}", text):
                if token not in keywords and token not in {"标题", "正文", "评论", "相关", "内容", "分析"}:
                    keywords.append(token)
                if len(keywords) >= 6:
                    break
        return keywords[:8]

    def _sentiment_label(self, distribution: dict[str, int]) -> str:
        if not distribution:
            return "以中性为主"
        dominant = Counter(distribution).most_common(1)[0][0]
        return {"positive": "偏正向", "neutral": "以中性为主", "negative": "偏负向"}.get(dominant, "以中性为主")

    def _representative_content(self, related_notes: list, analyses: list) -> str:
        titles = [note.title for note in related_notes[:2] if note.title]
        if titles:
            return "、".join(f"“{title}”" for title in titles)
        summaries = [analysis.summary for analysis in analyses[:2] if analysis.summary]
        return "、".join(f"“{summary[:40]}”" for summary in summaries) if summaries else "若干代表性帖子"

    def _reason_analysis(self, topic, keywords: list[str], sentiment_label: str, related_notes: list) -> str:
        interactions = sum((note.like_count or 0) + (note.comment_count or 0) * 3 + (note.collect_count or 0) * 2 for note in related_notes)
        keyword_text = "、".join(keywords[:4]) if keywords else topic.category
        return (
            f"该话题热度上升主要来自三个因素：一是{keyword_text}与学生日常学习生活直接相关，"
            f"容易引发同场景同学补充反馈；二是相关帖子累计互动约 {interactions}，说明讨论具有扩散基础；"
            f"三是当前情感{sentiment_label}，当体验改善、服务压力或通知变化被集中提及时，话题更容易进入热搜榜。"
        )

    def _risk_explanation(self, risk_level: str, category: str, sentiment_label: str, keywords: list[str]) -> str:
        keyword_text = "、".join(keywords[:3]) if keywords else category
        if risk_level == "high":
            return f"该话题被识别为高风险，可能涉及安全、秩序或基础服务连续性问题。当前关键词包括{keyword_text}，且情感{sentiment_label}，建议优先核实事实并发布处理口径。"
        if risk_level == "medium":
            return f"该话题为中风险，主要风险在于学生体验受影响后形成持续负向反馈。围绕{keyword_text}的讨论需要及时回应，避免信息不透明导致二次扩散。"
        return f"该话题当前为低风险，更多体现为常规校园信息分享或轻量体验反馈。仍建议观察{keyword_text}等关键词是否持续升温。"


class RemoteLLMService(LLMService):
    provider = "api"

    topic_system_prompt = (
        "你是一个高校校园舆情分析助手。你的任务是基于校园社交媒体帖子，生成客观、克制、"
        "可用于校园治理辅助决策的热点分析。不得编造未提供的信息，不得输出敏感个人信息，"
        "不得夸大风险。请严格输出 JSON，不要输出 Markdown。"
    )
    daily_system_prompt = (
        "你是高校校园热点日报生成助手。请根据今日热点榜、风险话题和情感分布，生成简洁、"
        "客观、适合项目展示的校园热点日报。不得编造未提供的信息。请严格输出 JSON，不要输出 Markdown。"
    )

    def __init__(self) -> None:
        self.api_base = settings.LLM_API_BASE
        self.api_key = settings.LLM_API_KEY
        self.model_name = settings.LLM_MODEL_NAME

    @property
    def available(self) -> bool:
        return bool(self.api_base and self.api_key and self.model_name)

    def generate_topic_insight(self, topic, related_notes: list, analyses: list) -> dict[str, Any]:
        self._ensure_configured()
        payload = self._topic_payload(topic, related_notes, analyses)
        content = self._chat(
            system_prompt=self.topic_system_prompt,
            user_prompt=(
                "请基于以下 JSON 数据生成热点分析，并严格返回指定 JSON 字段："
                "summary、reason_analysis、risk_explanation、suggested_department、"
                "action_suggestion、keywords、llm_provider。\n"
                "要求：summary 不少于80字；reason_analysis 不少于60字；"
                "action_suggestion 要具体；suggested_department 必须是中文部门名；"
                "keywords 为3到8个中文关键词。\n"
                + json.dumps(payload, ensure_ascii=False)
            ),
        )
        parsed = self._parse_json(content)
        return self._normalize_topic_result(parsed, provider="api")

    def generate_daily_summary(self, hot_topics: list, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        self._ensure_configured()
        payload = {
            "hot_topics": [
                {
                    "topic_name": topic.topic_name,
                    "category": topic.category,
                    "heat_score": round(topic.heat_score or 0, 2),
                    "note_count": topic.note_count,
                    "risk_level": topic.risk_level,
                    "sentiment_distribution": topic.sentiment_distribution or {},
                    "keywords": topic.keywords or [],
                    "suggested_department": topic.suggested_department,
                }
                for topic in hot_topics[:10]
            ],
            "stats": stats or {},
        }
        content = self._chat(
            system_prompt=self.daily_system_prompt,
            user_prompt=(
                "请基于以下热点数据生成日报，并严格输出 JSON："
                "overview、top_topics_summary、risk_summary、action_suggestions、llm_provider。\n"
                + json.dumps(payload, ensure_ascii=False)
            ),
        )
        parsed = self._parse_json(content)
        return {
            "overview": truncate_text(parsed.get("overview"), 800),
            "top_topics_summary": truncate_text(parsed.get("top_topics_summary"), 800),
            "risk_summary": truncate_text(parsed.get("risk_summary"), 800),
            "action_suggestions": truncate_text(parsed.get("action_suggestions"), 800),
            "llm_provider": "api",
        }

    def _ensure_configured(self) -> None:
        missing = []
        if not self.api_base:
            missing.append("LLM_API_BASE")
        if not self.api_key:
            missing.append("LLM_API_KEY")
        if not self.model_name:
            missing.append("LLM_MODEL_NAME")
        if missing:
            raise RuntimeError(f"远程大模型配置缺失: {', '.join(missing)}")

    def _endpoint(self) -> str:
        base = self.api_base.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        import httpx

        body = {
            "model": self.model_name,
            "temperature": settings.LLM_TEMPERATURE,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        last_error: Exception | None = None
        for _ in range(max(settings.LLM_MAX_RETRIES, 0) + 1):
            try:
                with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                    response = client.post(self._endpoint(), headers=headers, json=body)
                    response.raise_for_status()
                    data = response.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if not content:
                    raise RuntimeError("远程大模型返回内容为空")
                return content
            except Exception as exc:
                last_error = exc
        raise RuntimeError(f"远程大模型调用失败: {last_error}")

    def _topic_payload(self, topic, related_notes: list, analyses: list) -> dict[str, Any]:
        analysis_by_note_id = {analysis.note_id: analysis for analysis in analyses if analysis}
        notes = []
        for note in related_notes[:5]:
            analysis = analysis_by_note_id.get(note.id)
            notes.append(
                {
                    "note_id": note.note_id,
                    "title": truncate_text(note.title, 120),
                    "content": truncate_text(note.content, 300),
                    "comments": [truncate_text(comment, 120) for comment in (note.comments or [])[:3]],
                    "like_count": note.like_count,
                    "comment_count": note.comment_count,
                    "collect_count": note.collect_count,
                    "ocr_text": truncate_text(analysis.ocr_text if analysis else "", 300),
                    "image_summary": truncate_text(analysis.image_summary if analysis else "", 300),
                }
            )
        return {
            "topic_name": topic.topic_name,
            "category": topic.category,
            "heat_score": round(topic.heat_score or 0, 2),
            "note_count": topic.note_count,
            "risk_level": topic.risk_level,
            "sentiment_distribution": topic.sentiment_distribution or {},
            "current_keywords": topic.keywords or [],
            "representative_notes": notes,
        }

    def _parse_json(self, content: str) -> dict[str, Any]:
        text = content.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.S)
            if not match:
                raise RuntimeError("远程大模型返回内容不是 JSON")
            return json.loads(match.group(0))

    def _normalize_topic_result(self, data: dict[str, Any], provider: str) -> dict[str, Any]:
        keywords = data.get("keywords") or []
        if isinstance(keywords, str):
            keywords = [word.strip() for word in re.split(r"[,，、\s]+", keywords) if word.strip()]
        return {
            "summary": truncate_text(data.get("summary"), 1200),
            "reason_analysis": truncate_text(data.get("reason_analysis"), 1000),
            "risk_explanation": truncate_text(data.get("risk_explanation"), 1000),
            "suggested_department": truncate_text(data.get("suggested_department"), 120),
            "action_suggestion": truncate_text(data.get("action_suggestion"), 1000),
            "keywords": keywords[:8],
            "llm_provider": provider,
        }


class HybridLLMService(LLMService):
    provider = "hybrid"

    def __init__(self) -> None:
        self.remote = RemoteLLMService()
        self.mock = MockLLMService()
        self.fallback_count = 0
        self.api_success_count = 0
        self.last_errors: list[str] = []

    def generate_topic_insight(self, topic, related_notes: list, analyses: list) -> dict[str, Any]:
        try:
            result = self.remote.generate_topic_insight(topic, related_notes, analyses)
            self.api_success_count += 1
            return result
        except Exception as exc:
            self.fallback_count += 1
            self.last_errors.append(str(exc))
            result = self.mock.generate_topic_insight(topic, related_notes, analyses)
            result["llm_provider"] = "mock_fallback"
            return result

    def generate_daily_summary(self, hot_topics: list, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            result = self.remote.generate_daily_summary(hot_topics, stats)
            self.api_success_count += 1
            return result
        except Exception as exc:
            self.fallback_count += 1
            self.last_errors.append(str(exc))
            result = self.mock.generate_daily_summary(hot_topics, stats)
            result["llm_provider"] = "mock_fallback"
            return result


def get_llm_service() -> LLMService:
    if settings.LLM_PROVIDER == "api":
        return RemoteLLMService()
    if settings.LLM_PROVIDER == "hybrid":
        return HybridLLMService()
    return MockLLMService()


def llm_status() -> dict[str, Any]:
    return {
        "provider": settings.LLM_PROVIDER,
        "api_base_configured": bool(settings.LLM_API_BASE),
        "api_key_configured": bool(settings.LLM_API_KEY),
        "model_name": settings.LLM_MODEL_NAME,
        "real_llm_enabled": settings.LLM_PROVIDER in {"api", "hybrid"} and bool(settings.LLM_API_BASE and settings.LLM_API_KEY and settings.LLM_MODEL_NAME),
    }
