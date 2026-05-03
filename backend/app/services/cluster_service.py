import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.models.analysis import NoteAnalysis
from app.models.note import Note


NotesWithAnalysis = list[tuple[Note, NoteAnalysis]]


def _existing_image_path(image_path: Any) -> str | None:
    if not isinstance(image_path, str) or not image_path.strip():
        return None

    normalized = image_path.replace("\\", "/").strip()
    raw = Path(normalized)
    candidates = []
    if raw.is_absolute():
        candidates.append(raw)
    else:
        candidates.extend(
            [
                settings.PROJECT_ROOT / normalized,
                settings.BACKEND_DIR / normalized,
                settings.DATA_DIR / normalized,
            ]
        )
        if normalized.startswith("backend/"):
            candidates.append(settings.PROJECT_ROOT / normalized)
        if normalized.startswith("data/"):
            candidates.append(settings.BACKEND_DIR / normalized.removeprefix("data/"))
        if normalized.startswith("images/"):
            candidates.append(settings.DATA_DIR / normalized)

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return normalized
    return None


class TfidfClusterService:
    def __init__(self, topic_names: dict[str, str], risk_rank: dict[str, int]) -> None:
        self.topic_names = topic_names
        self.risk_rank = risk_rank

    def cluster(self, pairs: NotesWithAnalysis) -> list[dict[str, Any]]:
        if len(pairs) < 6:
            raise ValueError("帖子数量少于 6，跳过 TF-IDF 聚类")

        from sklearn.cluster import KMeans
        from sklearn.feature_extraction.text import TfidfVectorizer

        texts = [self._cluster_text(note, analysis) for note, analysis in pairs]
        vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            min_df=1,
            max_df=0.95,
        )
        matrix = vectorizer.fit_transform(texts)
        if matrix.shape[1] == 0:
            raise ValueError("TF-IDF 特征为空")

        cluster_count = min(max(3, int(math.sqrt(len(pairs)))), 10, len(pairs))
        model = KMeans(n_clusters=cluster_count, random_state=42, n_init=10)
        labels = model.fit_predict(matrix)

        grouped: dict[int, list[tuple[Note, NoteAnalysis]]] = {}
        grouped_indices: dict[int, list[int]] = {}
        for index, label in enumerate(labels):
            label_id = int(label)
            grouped.setdefault(label_id, []).append(pairs[index])
            grouped_indices.setdefault(label_id, []).append(index)

        if len(grouped) < 2:
            raise ValueError("TF-IDF 聚类结果过少")

        feature_names = vectorizer.get_feature_names_out()
        clusters: list[dict[str, Any]] = []
        for ordinal, (label, items) in enumerate(grouped.items(), start=1):
            keywords = self._extract_keywords(
                [texts[index] for index in grouped_indices[label]],
                self._top_tfidf_terms(matrix, grouped_indices[label], feature_names),
            )
            clusters.append(self._build_cluster(items, keywords, ordinal, "tfidf_kmeans"))

        return clusters

    def _cluster_text(self, note: Note, analysis: NoteAnalysis) -> str:
        if analysis.fused_text:
            return analysis.fused_text
        comments = " ".join(note.comments or [])
        parts = [
            note.title or "",
            note.content or "",
            comments,
            analysis.ocr_text or "",
            analysis.image_summary or "",
        ]
        return " ".join(part for part in parts if part).strip()

    def _top_tfidf_terms(self, matrix, indices: list[int], feature_names) -> list[str]:
        import numpy as np

        centroid = matrix[indices].mean(axis=0)
        weights = centroid.A1 if hasattr(centroid, "A1") else np.asarray(centroid).ravel()
        top_indices = weights.argsort()[-24:][::-1]
        terms: list[str] = []
        for index in top_indices:
            term = re.sub(r"\s+", "", feature_names[index])
            if 2 <= len(term) <= 8 and not term.isdigit() and term not in terms:
                terms.append(term)
        return terms

    def _extract_keywords(self, texts: list[str], tfidf_terms: list[str]) -> list[str]:
        corpus = "\n".join(texts)
        domain_keywords = [
            "排队",
            "窗口",
            "午饭",
            "晚饭",
            "梅园",
            "桃园",
            "橘园",
            "宿舍",
            "报修",
            "热水",
            "空调",
            "图书馆",
            "座位",
            "预约",
            "自习",
            "闭馆",
            "教务",
            "选课",
            "考试",
            "成绩",
            "活动",
            "社团",
            "报名",
            "体育馆",
            "场地",
            "篮球",
            "羽毛球",
            "校车",
            "班次",
            "四牌楼",
            "九龙湖",
            "丁家桥",
            "交通",
            "风景",
            "晚霞",
            "打卡",
            "后勤",
            "维修",
            "停水",
            "停电",
            "快递",
            "讲座",
            "比赛",
            "通知",
        ]
        counted = [
            (keyword, corpus.count(keyword))
            for keyword in domain_keywords
            if corpus.count(keyword) > 0
        ]
        counted.sort(key=lambda item: item[1], reverse=True)

        keywords: list[str] = []
        for keyword, _ in counted:
            if keyword not in keywords:
                keywords.append(keyword)
        for term in tfidf_terms:
            if term not in keywords and not self._is_low_value_term(term):
                keywords.append(term)
        return keywords[:8]

    def _is_low_value_term(self, term: str) -> bool:
        low_value = {"标题", "正文", "评论", "OCR", "图像", "理解", "互动", "相关", "帖子"}
        return any(word in term for word in low_value)

    def _build_cluster(
        self,
        items: NotesWithAnalysis,
        keywords: list[str],
        ordinal: int,
        cluster_method: str,
    ) -> dict[str, Any]:
        topics = Counter(analysis.topic or "校园综合" for _, analysis in items)
        category = topics.most_common(1)[0][0] if topics else "校园综合"
        sentiments = Counter(analysis.sentiment for _, analysis in items)
        risk_level = max(
            (analysis.risk_level or "low" for _, analysis in items),
            key=lambda level: self.risk_rank.get(level, 0),
        )
        summaries = [analysis.summary for _, analysis in items if analysis.summary]

        return {
            "category": category,
            "topic_name": self._topic_name(category, keywords, ordinal),
            "summary": self._build_summary(category, summaries, len(items), risk_level, sentiments, keywords),
            "note_count": len(items),
            "sentiment_distribution": dict(sentiments),
            "risk_level": risk_level,
            "representative_image": self._representative_image(items),
            "note_ids": [note.id for note, _ in items],
            "note_scores": [float(analysis.heat_score or 0) for _, analysis in items],
            "cluster_method": cluster_method,
        }

    def _topic_name(self, category: str, keywords: list[str], ordinal: int) -> str:
        keyword_set = set(keywords)
        if category == "食堂":
            if keyword_set & {"排队", "窗口", "午饭", "梅园"}:
                return "食堂排队与餐饮体验"
            return "食堂服务与校园餐饮"
        if category == "宿舍":
            if keyword_set & {"报修", "热水", "空调", "维修"}:
                return "宿舍设施与生活服务"
            return "宿舍生活体验讨论"
        if category == "图书馆":
            if keyword_set & {"座位", "预约", "自习", "闭馆"}:
                return "图书馆座位与学习空间"
            return "图书馆服务与学习资源"
        if category == "教务":
            return "教务系统与教学安排"
        if category == "校车/交通":
            return "跨校区交通与校车班次"
        if category == "校园活动":
            return "校园活动与学生参与"
        if category == "体育馆":
            return "体育场馆与运动服务"
        if category == "后勤服务":
            return "后勤维修与服务响应"
        if category == "讲座/比赛/通知":
            return "校园通知与学术活动"
        if category == "校园风景":
            return "校园风景与生活分享"
        return self.topic_names.get(category, f"校园热点话题 {ordinal}")

    def _representative_image(self, items: NotesWithAnalysis) -> str | None:
        sorted_items = sorted(items, key=lambda pair: pair[1].heat_score or 0, reverse=True)
        for note, _ in sorted_items:
            images = note.images or []
            for image in images:
                existing = _existing_image_path(image)
                if existing:
                    return existing
        return None

    def _build_summary(
        self,
        category: str,
        summaries: list[str],
        count: int,
        risk_level: str,
        sentiments: Counter,
        keywords: list[str],
    ) -> str:
        risk_label = {"low": "低风险", "medium": "中风险", "high": "高风险"}.get(risk_level, "低风险")
        sentiment = self._sentiment_label(sentiments)
        direction = "、".join(keywords[:4]) if keywords else self.topic_names.get(category, category)
        representative = "；".join(summaries[:2]) if summaries else "暂无代表性摘要"
        return (
            f"聚合到 {count} 条{category}相关帖子，主要讨论{direction}等方向。"
            f"整体情感{sentiment}，当前风险等级为{risk_label}。"
            f"代表性信息包括：{representative}"
        )

    def _sentiment_label(self, sentiments: Counter) -> str:
        if not sentiments:
            return "以中性为主"
        dominant = sentiments.most_common(1)[0][0]
        return {"positive": "偏正向", "negative": "偏负向", "neutral": "以中性为主"}.get(dominant, "以中性为主")


class TopicMiningAgent:
    agent_name = "Topic Mining Agent"

    topic_names = {
        "食堂": "食堂排队与餐饮体验",
        "宿舍": "宿舍设施与生活服务",
        "图书馆": "图书馆座位与学习空间",
        "教务": "教务系统与教学安排",
        "校园活动": "校园活动与学生参与",
        "体育馆": "体育场馆与运动服务",
        "校车/交通": "跨校区交通与校车班次",
        "校园风景": "校园风景与生活分享",
        "后勤服务": "后勤维修与服务响应",
        "讲座/比赛/通知": "校园通知与学术活动",
        "校园综合": "校园综合讨论",
    }

    risk_rank = {"low": 0, "medium": 1, "high": 2}

    def __init__(self) -> None:
        self.last_cluster_method = "rule_based"
        self.last_cluster_message = ""

    def build_clusters(self, pairs: NotesWithAnalysis) -> list[dict[str, Any]]:
        try:
            clusters = TfidfClusterService(self.topic_names, self.risk_rank).cluster(pairs)
            self.last_cluster_method = "tfidf_kmeans"
            self.last_cluster_message = f"TF-IDF 自动主题聚类完成，生成 {len(clusters)} 个热点话题"
            return clusters
        except Exception as exc:
            clusters = self.rule_based_grouping(pairs)
            self.last_cluster_method = "rule_based"
            self.last_cluster_message = f"帖子数量较少或聚类失败，已回退到规则主题聚合，生成 {len(clusters)} 个热点话题"
            if exc:
                self.last_cluster_message += f"（原因：{exc}）"
            return clusters

    def rule_based_grouping(self, pairs: NotesWithAnalysis) -> list[dict[str, Any]]:
        grouped: dict[str, NotesWithAnalysis] = {}
        for note, analysis in pairs:
            grouped.setdefault(analysis.topic or "校园综合", []).append((note, analysis))

        clusters: list[dict[str, Any]] = []
        for topic, items in grouped.items():
            sentiments = Counter(analysis.sentiment for _, analysis in items)
            risk_level = max(
                (analysis.risk_level or "low" for _, analysis in items),
                key=lambda level: self.risk_rank.get(level, 0),
            )
            representative_image = self._representative_image(items)
            summaries = [analysis.summary for _, analysis in items if analysis.summary]
            clusters.append(
                {
                    "category": topic,
                    "topic_name": self.topic_names.get(topic, topic),
                    "summary": self._build_summary(topic, summaries, len(items), risk_level, sentiments),
                    "note_count": len(items),
                    "sentiment_distribution": dict(sentiments),
                    "risk_level": risk_level,
                    "representative_image": representative_image,
                    "note_ids": [note.id for note, _ in items],
                    "note_scores": [float(analysis.heat_score or 0) for _, analysis in items],
                    "cluster_method": "rule_based",
                }
            )
        return clusters

    group_by_topic = rule_based_grouping

    def _representative_image(self, items: NotesWithAnalysis) -> str | None:
        sorted_items = sorted(items, key=lambda pair: pair[1].heat_score or 0, reverse=True)
        for note, _ in sorted_items:
            images = note.images or []
            for image in images:
                existing = _existing_image_path(image)
                if existing:
                    return existing
        return None

    def _build_summary(
        self,
        topic: str,
        summaries: list[str],
        count: int,
        risk_level: str,
        sentiments: Counter,
    ) -> str:
        risk_label = {"low": "低风险", "medium": "中风险", "high": "高风险"}.get(risk_level, "低风险")
        sentiment = self._sentiment_label(sentiments)
        sample = "；".join(summaries[:2]) if summaries else "暂无代表性摘要"
        return (
            f"聚合到 {count} 条{topic}相关帖子，主要讨论{self.topic_names.get(topic, topic)}。"
            f"整体情感{sentiment}，当前风险等级为{risk_label}。代表性信息包括：{sample}"
        )

    def _sentiment_label(self, sentiments: Counter) -> str:
        if not sentiments:
            return "以中性为主"
        dominant = sentiments.most_common(1)[0][0]
        return {"positive": "偏正向", "negative": "偏负向", "neutral": "以中性为主"}.get(dominant, "以中性为主")
