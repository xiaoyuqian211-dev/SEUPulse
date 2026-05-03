from app.models.note import Note
from app.services.preprocess import CleanedNote


class MultimodalFusionAgent:
    agent_name = "Multimodal Fusion Agent"

    def fuse(
        self,
        note: Note,
        cleaned: CleanedNote,
        ocr_text: str,
        image_summary: str,
    ) -> str:
        parts = [
            f"标题: {cleaned.title}",
            f"正文: {cleaned.content}",
            "评论: " + "；".join(cleaned.comments),
            f"OCR: {ocr_text}",
            f"图像理解: {image_summary}",
            f"互动: 点赞{note.like_count} 评论{note.comment_count} 收藏{note.collect_count}",
        ]
        return "\n".join(part for part in parts if part and not part.endswith(": "))
