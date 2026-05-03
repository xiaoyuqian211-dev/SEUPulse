from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.core.config import settings

SUPPORTED_REAL_OCR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def resolve_image_path(image_path: str) -> Path:
    raw = Path(image_path)
    candidates = [
        raw,
        settings.PROJECT_ROOT / raw,
        settings.BACKEND_DIR / raw,
        settings.IMAGE_DIR / raw.name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return settings.IMAGE_DIR / raw.name


class OCRService(ABC):
    @abstractmethod
    def extract_text(self, image_path: str) -> str:
        raise NotImplementedError

    def extract_many(self, image_paths: list[str]) -> str:
        texts = [self.extract_text(path) for path in image_paths]
        return "\n".join(text for text in texts if text)

    def reset_stats(self) -> None:
        return None

    def get_stats(self) -> dict[str, Any]:
        return {}


class MockOCRService(OCRService):
    keyword_text = {
        "canteen": "OCR识别: 梅园食堂 午餐高峰 排队窗口 今日特供",
        "dorm": "OCR识别: 宿舍报修 水电维修 值班电话",
        "library": "OCR识别: 图书馆 座位预约 闭馆提醒",
        "academic": "OCR识别: 教务通知 选课 考试安排 成绩复核",
        "activity": "OCR识别: 校园活动 报名 二维码",
        "gym": "OCR识别: 体育馆 场地预约 开放时间",
        "shuttle": "OCR识别: 校车 时刻表 九龙湖 四牌楼",
        "scenery": "OCR识别: 东南大学 校园风景 打卡点",
        "logistics": "OCR识别: 后勤服务 维修 工单 反馈",
        "lecture": "OCR识别: 学术讲座 比赛 通知 报名",
    }

    def extract_text(self, image_path: str) -> str:
        path = resolve_image_path(image_path)
        sidecar = path.with_suffix(".txt")
        if sidecar.exists():
            return sidecar.read_text(encoding="utf-8").strip()

        lowered = path.name.lower()
        for key, value in self.keyword_text.items():
            if key in lowered:
                return value
        return "OCR识别: 图片文字较少，未发现明显文本"

    def provider_for(self, image_path: str) -> str:
        path = resolve_image_path(image_path)
        if path.with_suffix(".txt").exists():
            return "txt_sidecar"
        return "mock"


class RapidOCRService(OCRService):
    def __init__(self) -> None:
        self._engine = None
        self.available = False
        self.error = ""
        self._init_engine()

    def _init_engine(self) -> None:
        try:
            from rapidocr_onnxruntime import RapidOCR  # type: ignore

            self._engine = RapidOCR()
            self.available = True
        except Exception as exc:
            self.available = False
            self.error = str(exc)

    def _ensure_available(self):
        if not self.available or self._engine is None:
            raise RuntimeError(self.error or "RapidOCR 不可用")
        return self._engine

    def extract_text(self, image_path: str) -> str:
        engine = self._ensure_available()
        path = resolve_image_path(image_path)

        if not path.exists():
            raise FileNotFoundError(f"OCR 图片不存在: {path}")
        if path.suffix.lower() not in SUPPORTED_REAL_OCR_EXTENSIONS:
            raise ValueError(f"RapidOCR 暂不支持该图片格式: {path.suffix}")

        try:
            result, _ = engine(str(path))
        except Exception as exc:
            raise RuntimeError(f"RapidOCR 识别失败: {exc}") from exc

        texts = self._parse_result(result)
        if not texts:
            raise RuntimeError("RapidOCR 未识别到文本")
        return "\n".join(texts)

    def _parse_result(self, result: Any) -> list[str]:
        texts: list[str] = []
        for item in result or []:
            text = ""
            if isinstance(item, dict):
                text = str(item.get("text") or item.get("rec_text") or "")
            elif isinstance(item, (list, tuple)):
                if len(item) >= 2 and isinstance(item[1], str):
                    text = item[1]
                elif len(item) >= 2 and isinstance(item[1], (list, tuple)) and item[1]:
                    text = str(item[1][0])
            if text.strip() and text.strip() not in texts:
                texts.append(text.strip())
        return texts


class PaddleOCRService(OCRService):
    def __init__(self) -> None:
        self._engine = None
        self.available = False
        self.error = ""
        self._init_engine()

    def _init_engine(self) -> None:
        try:
            from paddleocr import PaddleOCR  # type: ignore

            try:
                self._engine = PaddleOCR(use_angle_cls=True, lang="ch")
            except TypeError:
                self._engine = PaddleOCR(lang="ch")
            self.available = True
        except Exception as exc:
            self.available = False
            self.error = str(exc)

    def _ensure_available(self):
        if not self.available or self._engine is None:
            raise RuntimeError(self.error or "PaddleOCR 不可用")
        return self._engine

    def extract_text(self, image_path: str) -> str:
        engine = self._ensure_available()
        path = resolve_image_path(image_path)

        if not path.exists():
            raise FileNotFoundError(f"OCR 图片不存在: {path}")
        if path.suffix.lower() not in SUPPORTED_REAL_OCR_EXTENSIONS:
            raise ValueError(f"真实 OCR 暂不支持该图片格式: {path.suffix}")

        try:
            result = engine.ocr(str(path), cls=True)
        except TypeError:
            result = engine.ocr(str(path))
        return self._parse_result(result)

    def _parse_result(self, result: Any) -> str:
        texts: list[str] = []

        def add_text(value: Any) -> None:
            if isinstance(value, str):
                clean = value.strip()
                if clean and clean not in texts:
                    texts.append(clean)

        def walk(node: Any) -> None:
            if node is None:
                return
            if isinstance(node, dict):
                for key in ("rec_texts", "texts"):
                    value = node.get(key)
                    if isinstance(value, list):
                        for item in value:
                            add_text(item)
                for key in ("text", "transcription", "label"):
                    add_text(node.get(key))
                for key in ("res", "result", "results", "ocr_res", "pages", "data"):
                    walk(node.get(key))
                return
            if isinstance(node, (list, tuple)):
                if len(node) >= 2 and isinstance(node[1], (list, tuple)) and node[1]:
                    add_text(node[1][0])
                for item in node:
                    walk(item)
                return
            add_text(node)

        walk(result)
        return "\n".join(texts)


class HybridOCRService(OCRService):
    def __init__(self, enable_real: bool | None = None) -> None:
        self.mock = MockOCRService()
        self.enable_real = settings.ENABLE_REAL_OCR if enable_real is None else enable_real
        self.rapid = RapidOCRService() if self.enable_real else None
        self.paddle: PaddleOCRService | None = None
        self.reset_stats()

    def reset_stats(self) -> None:
        self.real_attempt_count = 0
        self.real_success_count = 0
        self.mock_count = 0
        self.fallback_count = 0
        self.provider_counts = {"rapidocr": 0, "paddleocr": 0, "txt_sidecar": 0, "mock": 0}
        self.last_warnings: list[str] = []

    def get_stats(self) -> dict[str, Any]:
        return {
            "provider": "hybrid",
            "enable_real": self.enable_real,
            "rapid_available": bool(self.rapid and self.rapid.available),
            "paddle_available": bool(self.paddle and self.paddle.available),
            "real_available": bool((self.rapid and self.rapid.available) or (self.paddle and self.paddle.available)),
            "real_attempt_count": self.real_attempt_count,
            "real_success_count": self.real_success_count,
            "mock_count": self.mock_count,
            "fallback_count": self.fallback_count,
            "provider_counts": self.provider_counts,
            "last_warnings": self.last_warnings[-5:],
        }

    def extract_text(self, image_path: str) -> str:
        path = resolve_image_path(image_path)
        if self.enable_real and path.suffix.lower() in SUPPORTED_REAL_OCR_EXTENSIONS:
            rapid_text = self._try_rapid(image_path)
            if rapid_text:
                return rapid_text

            paddle_text = self._try_paddle(image_path)
            if paddle_text:
                return paddle_text
        elif self.enable_real:
            self.fallback_count += 1
            self.last_warnings.append(f"{Path(image_path).name}: 真实 OCR 不支持 {path.suffix or '无扩展名'}，使用 Mock 兜底")

        text = self.mock.extract_text(image_path)
        if text:
            self.mock_count += 1
            provider = self.mock.provider_for(image_path)
            self.provider_counts[provider] = self.provider_counts.get(provider, 0) + 1
        return text

    def _try_rapid(self, image_path: str) -> str:
        if not self.rapid:
            return ""
        self.real_attempt_count += 1
        try:
            text = self.rapid.extract_text(image_path)
            if text.strip():
                self.real_success_count += 1
                self.provider_counts["rapidocr"] += 1
                return text.strip()
            self.fallback_count += 1
            self.last_warnings.append(f"{Path(image_path).name}: RapidOCR 返回空结果")
        except Exception as exc:
            self.fallback_count += 1
            self.last_warnings.append(f"{Path(image_path).name}: {exc}")
        return ""

    def _try_paddle(self, image_path: str) -> str:
        if self.paddle is None:
            self.paddle = PaddleOCRService()
        self.real_attempt_count += 1
        try:
            text = self.paddle.extract_text(image_path)
            if text.strip():
                self.real_success_count += 1
                self.provider_counts["paddleocr"] += 1
                return text.strip()
            self.fallback_count += 1
            self.last_warnings.append(f"{Path(image_path).name}: PaddleOCR 返回空结果")
        except Exception as exc:
            self.fallback_count += 1
            self.last_warnings.append(f"{Path(image_path).name}: {exc}")
        return ""


def get_ocr_service() -> OCRService:
    provider = settings.OCR_PROVIDER
    if provider == "mock":
        return MockOCRService()
    if provider == "real":
        return HybridOCRService(enable_real=True)
    return HybridOCRService(enable_real=settings.ENABLE_REAL_OCR)
