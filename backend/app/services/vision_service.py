from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class VisionService(ABC):
    @abstractmethod
    def understand_image(self, image_path: str) -> dict[str, Any]:
        raise NotImplementedError

    def understand_many(self, image_paths: list[str]) -> list[dict[str, Any]]:
        return [self.understand_image(path) for path in image_paths]

    def summarize_many(self, results: list[dict[str, Any]]) -> str:
        return "；".join(result.get("summary", "") for result in results if result.get("summary"))


class MockVisionService(VisionService):
    templates = {
        "canteen": {
            "scene": "校园食堂",
            "objects": ["排队人群", "窗口", "餐盘"],
            "image_type": "现场照片",
            "event_type": "餐饮服务",
            "sentiment_hint": "negative",
            "summary": "图片显示食堂窗口附近人流集中，可能与午餐排队和供餐效率有关。",
        },
        "dorm": {
            "scene": "学生宿舍",
            "objects": ["宿舍楼", "维修提示", "水电设施"],
            "image_type": "现场照片",
            "event_type": "住宿生活",
            "sentiment_hint": "neutral",
            "summary": "图片与宿舍设施、维修或生活服务反馈相关。",
        },
        "library": {
            "scene": "图书馆",
            "objects": ["自习座位", "预约屏幕", "书架"],
            "image_type": "现场照片",
            "event_type": "学习空间",
            "sentiment_hint": "neutral",
            "summary": "图片呈现图书馆学习空间和座位资源使用情况。",
        },
        "academic": {
            "scene": "教务系统",
            "objects": ["通知页面", "课程信息", "考试安排"],
            "image_type": "截图",
            "event_type": "教学管理",
            "sentiment_hint": "negative",
            "summary": "图片像是教务通知或系统截图，可能涉及选课、考试或成绩信息。",
        },
        "activity": {
            "scene": "校园活动现场",
            "objects": ["海报", "舞台", "报名二维码"],
            "image_type": "海报/现场图",
            "event_type": "校园活动",
            "sentiment_hint": "positive",
            "summary": "图片展示校园活动或社团报名信息，传播意愿较强。",
        },
        "gym": {
            "scene": "体育馆",
            "objects": ["球场", "预约信息", "运动人群"],
            "image_type": "现场照片",
            "event_type": "体育运动",
            "sentiment_hint": "neutral",
            "summary": "图片与体育馆开放、场地预约和运动参与相关。",
        },
        "shuttle": {
            "scene": "校园交通",
            "objects": ["校车", "站点", "时刻表"],
            "image_type": "现场照片/截图",
            "event_type": "交通出行",
            "sentiment_hint": "negative",
            "summary": "图片指向校车班次、站点排队或跨校区交通问题。",
        },
        "scenery": {
            "scene": "校园风景",
            "objects": ["建筑", "树木", "湖面"],
            "image_type": "风景照片",
            "event_type": "校园传播",
            "sentiment_hint": "positive",
            "summary": "图片呈现东南大学校园景观，适合正向传播和打卡扩散。",
        },
        "logistics": {
            "scene": "后勤服务",
            "objects": ["维修单", "公告", "设备"],
            "image_type": "现场照片/截图",
            "event_type": "后勤保障",
            "sentiment_hint": "negative",
            "summary": "图片与后勤维修、服务响应或设施状态有关。",
        },
        "lecture": {
            "scene": "学术讲座或比赛通知",
            "objects": ["海报", "讲座信息", "比赛安排"],
            "image_type": "通知海报",
            "event_type": "学术竞赛",
            "sentiment_hint": "positive",
            "summary": "图片展示讲座、竞赛或通知内容，具有信息扩散价值。",
        },
    }

    def understand_image(self, image_path: str) -> dict[str, Any]:
        name = Path(image_path).name.lower()
        for key, template in self.templates.items():
            if key in name:
                return {"image_path": image_path, **template}
        return {
            "image_path": image_path,
            "scene": "校园场景",
            "objects": ["图片内容"],
            "image_type": "未知",
            "event_type": "校园信息",
            "sentiment_hint": "neutral",
            "summary": "图片内容无法精确识别，暂按普通校园图片处理。",
        }


class VLMVisionService(VisionService):
    def understand_image(self, image_path: str) -> dict[str, Any]:
        # TODO: 在这里接入 Qwen2.5-VL、MiniCPM-V、InternVL 或云端多模态模型 API。
        raise NotImplementedError("VLMVisionService 尚未启用，请接入真实视觉模型后使用。")
