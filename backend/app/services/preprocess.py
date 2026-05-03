import re
from dataclasses import dataclass

from app.models.note import Note


@dataclass
class CleanedNote:
    title: str
    content: str
    comments: list[str]
    images: list[str]


class CleanerAgent:
    agent_name = "Cleaner Agent"

    def normalize_text(self, text: str | None) -> str:
        if not text:
            return ""
        text = re.sub(r"\s+", " ", text)
        text = text.replace("\u200b", "")
        return text.strip()

    def dedupe_comments(self, comments: list[str] | None) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for comment in comments or []:
            clean = self.normalize_text(comment)
            if clean and clean not in seen:
                seen.add(clean)
                result.append(clean)
        return result

    def clean_note(self, note: Note) -> CleanedNote:
        images = [img for img in (note.images or []) if isinstance(img, str) and img.strip()]
        return CleanedNote(
            title=self.normalize_text(note.title),
            content=self.normalize_text(note.content),
            comments=self.dedupe_comments(note.comments),
            images=images,
        )
