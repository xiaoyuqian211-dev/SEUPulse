import time
import uuid
from pathlib import Path
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.models.analysis import NoteAnalysis
from app.models.hot_topic import HotTopic
from app.models.note import Note
from app.models.pipeline_log import PipelineLog
from app.services.cluster_service import TopicMiningAgent
from app.services.data_loader import OfflineDataLoaderAgent
from app.services.fusion_service import MultimodalFusionAgent
from app.services.ocr_service import MockOCRService, get_ocr_service
from app.services.preprocess import CleanerAgent, CleanedNote
from app.services.ranking_service import RankingAgent
from app.services.report_service import ReportGenerationAgent
from app.services.text_analyzer import TextUnderstandingAgent
from app.services.vision_service import MockVisionService


class PipelineRunner:
    def __init__(self) -> None:
        self.loader = OfflineDataLoaderAgent()
        self.cleaner = CleanerAgent()
        self.ocr = get_ocr_service()
        self.ocr_fallback = MockOCRService()
        self.vision = MockVisionService()
        self.fusion = MultimodalFusionAgent()
        self.text = TextUnderstandingAgent()
        self.cluster = TopicMiningAgent()
        self.ranking = RankingAgent()
        self.report = ReportGenerationAgent()

    def log_agent(
        self,
        db: Session,
        run_id: str,
        agent_name: str,
        stage: str,
        status: str,
        message: str,
        input_count: int | None = None,
        output_count: int | None = None,
        duration_ms: float | None = None,
    ) -> None:
        db.add(
            PipelineLog(
                run_id=run_id,
                agent_name=agent_name,
                stage=stage,
                status=status,
                message=message,
                input_count=input_count,
                output_count=output_count,
                duration_ms=duration_ms,
            )
        )
        db.commit()

    def _run_agent(
        self,
        db: Session,
        run_id: str,
        agent_name: str,
        stage: str,
        running_message: str,
        success_message: str,
        func: Callable[[], dict[str, Any]],
        input_count: int | None = None,
    ) -> dict[str, Any]:
        self.log_agent(
            db=db,
            run_id=run_id,
            agent_name=agent_name,
            stage=stage,
            status="running",
            message=running_message,
            input_count=input_count,
        )

        start = time.perf_counter()
        try:
            result = func()
            duration_ms = (time.perf_counter() - start) * 1000
            self.log_agent(
                db=db,
                run_id=run_id,
                agent_name=agent_name,
                stage=stage,
                status="success",
                message=str(result.get("message") or success_message),
                input_count=result.get("input_count", input_count),
                output_count=result.get("output_count"),
                duration_ms=duration_ms,
            )
            return result
        except Exception as exc:
            db.rollback()
            duration_ms = (time.perf_counter() - start) * 1000
            self.log_agent(
                db=db,
                run_id=run_id,
                agent_name=agent_name,
                stage=stage,
                status="failed",
                message=str(exc),
                input_count=input_count,
                duration_ms=duration_ms,
            )
            raise

    def run(self, db: Session, raw_data_path: str | Path | None = None) -> dict[str, object]:
        run_id = uuid.uuid4().hex[:12]

        source_info = self.loader.source_info(raw_data_path)
        raw_count = int(source_info["line_count"]) if source_info["exists"] else None

        def load_notes() -> dict[str, Any]:
            latest_source_info = self.loader.source_info(raw_data_path)
            if not latest_source_info["exists"]:
                raise FileNotFoundError(f"离线数据文件不存在：{latest_source_info['resolved_path']}")

            input_count = int(latest_source_info["line_count"])
            db.query(HotTopic).delete()
            db.query(NoteAnalysis).delete()
            db.query(Note).delete()
            db.commit()

            output_count = self.loader.import_notes(db, raw_data_path)
            return {
                "message": (
                    "导入离线帖子数据完成，"
                    f"数据源：{latest_source_info['resolved_path']}，"
                    f"读取 {input_count} 条，入库 {output_count} 条"
                ),
                "input_count": input_count,
                "output_count": output_count,
                "data_source_path": latest_source_info["resolved_path"],
                "raw_notes_path": latest_source_info["raw_notes_path"],
            }

        load_result = self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.loader.agent_name,
            stage="data_loader",
            running_message=(
                "正在读取离线 JSONL 数据，"
                f"RAW_NOTES_PATH={source_info['raw_notes_path']}，"
                f"resolved_path={source_info['resolved_path']}，"
                f"exists={source_info['exists']}，"
                f"line_count={source_info['line_count']}"
            ),
            success_message="导入离线帖子数据完成",
            input_count=raw_count,
            func=load_notes,
        )
        imported_count = int(load_result.get("output_count") or 0)
        raw_count = int(load_result.get("input_count") or 0)
        data_source_path = str(load_result.get("data_source_path") or source_info["resolved_path"])

        notes = db.query(Note).order_by(Note.publish_time.desc().nullslast()).all()
        cleaned_map: dict[int, CleanedNote] = {}

        def clean_notes() -> dict[str, Any]:
            for note in notes:
                cleaned_map[note.id] = self.cleaner.clean_note(note)
            return {
                "message": "帖子清洗与去重完成",
                "output_count": len(cleaned_map),
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.cleaner.agent_name,
            stage="cleaner",
            running_message="正在清洗文本、评论和图片字段",
            success_message="帖子清洗与去重完成",
            input_count=len(notes),
            func=clean_notes,
        )

        image_count = sum(len(cleaned.images) for cleaned in cleaned_map.values())
        ocr_map: dict[int, str] = {}

        def extract_ocr() -> dict[str, Any]:
            self.ocr.reset_stats()
            output_count = 0
            emergency_fallback_count = 0
            for note in notes:
                text_parts: list[str] = []
                for image_path in cleaned_map[note.id].images:
                    try:
                        text = self.ocr.extract_text(image_path)
                    except Exception:
                        text = self.ocr_fallback.extract_text(image_path)
                        emergency_fallback_count += 1
                    if text:
                        output_count += 1
                        text_parts.append(text)
                ocr_map[note.id] = "\n".join(text_parts)
            stats = self.ocr.get_stats()
            fallback_count = int(stats.get("fallback_count") or 0) + emergency_fallback_count
            provider_counts = stats.get("provider_counts") or {}
            message = "图片 OCR 文字提取完成"
            if fallback_count:
                message = "图片 OCR 文字提取完成，部分图片使用 Mock 兜底"
            if provider_counts:
                source_text = "，".join(
                    f"{provider}:{count}"
                    for provider, count in provider_counts.items()
                    if count
                )
                if source_text:
                    message = f"{message}（来源：{source_text}）"
            return {
                "message": message,
                "output_count": output_count,
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name="OCR Agent",
            stage="ocr",
            running_message="正在对帖子图片执行 OCR",
            success_message="图片 OCR 文字提取完成",
            input_count=image_count,
            func=extract_ocr,
        )

        image_results_map: dict[int, list[dict[str, Any]]] = {}
        image_summary_map: dict[int, str] = {}

        def understand_images() -> dict[str, Any]:
            output_count = 0
            for note in notes:
                results = self.vision.understand_many(cleaned_map[note.id].images)
                image_results_map[note.id] = results
                image_summary_map[note.id] = self.vision.summarize_many(results)
                output_count += len(results)
            return {
                "message": "图像场景与事件理解完成",
                "output_count": output_count,
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name="Vision Understanding Agent",
            stage="vision",
            running_message="正在分析图片场景、对象和事件",
            success_message="图像场景与事件理解完成",
            input_count=image_count,
            func=understand_images,
        )

        fused_text_map: dict[int, str] = {}

        def fuse_notes() -> dict[str, Any]:
            for note in notes:
                fused_text_map[note.id] = self.fusion.fuse(
                    note=note,
                    cleaned=cleaned_map[note.id],
                    ocr_text=ocr_map.get(note.id, ""),
                    image_summary=image_summary_map.get(note.id, ""),
                )
            return {
                "message": "图文融合表示生成完成",
                "output_count": len(fused_text_map),
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.fusion.agent_name,
            stage="fusion",
            running_message="正在融合标题、正文、评论、OCR 和图像摘要",
            success_message="图文融合表示生成完成",
            input_count=len(notes),
            func=fuse_notes,
        )

        analysis_pairs: list[tuple[Note, NoteAnalysis]] = []

        def analyze_texts() -> dict[str, Any]:
            for note in notes:
                fused_text = fused_text_map[note.id]
                text_result = self.text.analyze(fused_text)
                analysis = NoteAnalysis(
                    note_id=note.id,
                    ocr_text=ocr_map.get(note.id, ""),
                    image_summary=image_summary_map.get(note.id, ""),
                    image_analysis=image_results_map.get(note.id, []),
                    topic=str(text_result["topic"]),
                    sentiment=str(text_result["sentiment"]),
                    risk_level=str(text_result["risk_level"]),
                    campus_related=bool(text_result["campus_related"]),
                    importance_score=float(text_result["importance_score"]),
                    multimodal_score=self._multimodal_score(
                        cleaned_map[note.id].images,
                        ocr_map.get(note.id, ""),
                        image_summary_map.get(note.id, ""),
                    ),
                    heat_score=0.0,
                    summary=str(text_result["summary"]),
                    fused_text=fused_text,
                )
                db.add(analysis)
                analysis_pairs.append((note, analysis))
            db.commit()
            return {
                "message": "文本语义分析与风险识别完成",
                "output_count": len(analysis_pairs),
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.text.agent_name,
            stage="text_understanding",
            running_message="正在执行主题、情感、风险和重要性分析",
            success_message="文本语义分析与风险识别完成",
            input_count=len(notes),
            func=analyze_texts,
        )

        clusters_holder: dict[str, list[dict[str, Any]]] = {"items": []}

        def mine_topics() -> dict[str, Any]:
            clusters = self.cluster.build_clusters(analysis_pairs)
            clusters_holder["items"] = clusters
            return {
                "message": self.cluster.last_cluster_message or "热点话题聚合完成",
                "output_count": len(clusters),
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.cluster.agent_name,
            stage="topic_mining",
            running_message="正在将已分析帖子聚合为热点话题",
            success_message="热点话题聚合完成",
            input_count=len(analysis_pairs),
            func=mine_topics,
        )

        reference_time = max((note.publish_time for note in notes if note.publish_time), default=None)

        def rank_topics() -> dict[str, Any]:
            note_scores: dict[int, float] = {}
            for note, analysis in analysis_pairs:
                analysis.heat_score = self.ranking.score_note(note, analysis, reference_time)
                note_scores[note.id] = analysis.heat_score

            clusters = clusters_holder["items"]
            for cluster in clusters:
                cluster["note_scores"] = [note_scores.get(note_id, 0.0) for note_id in cluster["note_ids"]]

            ranked_clusters = self.ranking.rank_clusters(clusters)
            for index, cluster in enumerate(ranked_clusters, start=1):
                db.add(
                    HotTopic(
                        topic_id=f"hot_{index:03d}",
                        topic_name=cluster["topic_name"],
                        category=cluster["category"],
                        summary=cluster["summary"],
                        heat_score=cluster["heat_score"],
                        note_count=cluster["note_count"],
                        sentiment_distribution=cluster["sentiment_distribution"],
                        risk_level=cluster["risk_level"],
                        representative_image=cluster["representative_image"],
                        note_ids=cluster["note_ids"],
                    )
                )
            db.commit()
            return {
                "message": "综合热度评分与排序完成",
                "output_count": len(ranked_clusters),
            }

        self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.ranking.agent_name,
            stage="ranking",
            running_message="正在计算单帖和话题综合热度分",
            success_message="综合热度评分与排序完成",
            input_count=len(clusters_holder["items"]),
            func=rank_topics,
        )

        topics = db.query(HotTopic).order_by(HotTopic.heat_score.desc()).all()

        def generate_report() -> dict[str, Any]:
            success_count = self.report.enrich_topics(db, topics)
            report = self.report.generate(topics)
            if self.report.last_provider == "api":
                message = "热点摘要与处置建议生成完成，当前使用远程大模型 API"
            elif self.report.last_provider == "mock_fallback":
                message = "热点摘要与处置建议生成完成，部分话题因 API 失败使用 Mock 兜底"
            else:
                message = "热点摘要与处置建议生成完成，当前使用 Mock LLM"
            return {
                "message": message,
                "output_count": success_count,
                "report": report,
            }

        report_result = self._run_agent(
            db=db,
            run_id=run_id,
            agent_name=self.report.agent_name,
            stage="report_generation",
            running_message="正在生成热点摘要、风险解释和处置建议",
            success_message="热点摘要与处置建议生成完成",
            input_count=len(topics),
            func=generate_report,
        )

        return {
            "run_id": run_id,
            "status": "success",
            "imported": imported_count,
            "loaded_count": imported_count,
            "raw_count": raw_count,
            "data_source_path": data_source_path,
            "note_count": len(notes),
            "topic_count": len(topics),
            "top_topic": topics[0].topic_name if topics else None,
            "report": report_result.get("report"),
            "message": "pipeline completed",
        }

    def _multimodal_score(self, images: list[str], ocr_text: str, image_summary: str) -> float:
        score = 0.0
        if images:
            score += 45
        if ocr_text:
            score += 30
        if image_summary:
            score += 25
        return min(score, 100.0)
