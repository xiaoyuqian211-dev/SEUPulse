from collections import Counter


class TextUnderstandingAgent:
    agent_name = "Text Understanding Agent"

    topic_keywords = {
        "食堂": ["食堂", "梅园", "桃园", "橘园", "排队", "饭菜", "窗口", "午饭", "晚饭", "餐"],
        "宿舍": ["宿舍", "寝室", "热水", "空调", "门禁", "报修", "水电", "洗衣机"],
        "图书馆": ["图书馆", "自习", "座位", "预约", "闭馆", "李文正", "借书"],
        "教务": ["教务", "选课", "考试", "成绩", "培养方案", "课表", "系统", "补退选"],
        "校园活动": ["活动", "社团", "音乐节", "晚会", "志愿", "报名", "摆摊"],
        "体育馆": ["体育馆", "健身", "球场", "预约场地", "羽毛球", "篮球", "游泳"],
        "校车/交通": ["校车", "班车", "地铁", "交通", "九龙湖", "四牌楼", "丁家桥", "站点"],
        "校园风景": ["风景", "梧桐", "樱花", "雪", "晚霞", "建筑", "打卡", "校园照"],
        "后勤服务": ["后勤", "维修", "物业", "工单", "快递", "停水", "停电", "食堂投诉"],
        "讲座/比赛/通知": ["讲座", "比赛", "通知", "竞赛", "宣讲", "报名截止", "学术"],
    }

    positive_words = ["好看", "喜欢", "方便", "高效", "精彩", "治愈", "推荐", "顺利", "开心", "漂亮"]
    negative_words = ["无语", "离谱", "太久", "拥堵", "崩", "坏", "投诉", "焦虑", "吵", "排队", "延误", "停电", "停水"]
    risk_high_words = ["火灾", "受伤", "事故", "诈骗", "冲突", "严重", "停电", "停水", "安全隐患"]
    risk_medium_words = ["投诉", "故障", "拥堵", "延误", "报修", "排队", "系统崩", "噪音"]
    campus_words = ["东南大学", "九龙湖", "四牌楼", "丁家桥", "梅园", "桃园", "橘园", "李文正", "教务", "校车", "宿舍"]

    def classify_topic(self, text: str) -> str:
        scores: Counter[str] = Counter()
        for topic, keywords in self.topic_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    scores[topic] += 1
        if not scores:
            return "校园综合"
        return scores.most_common(1)[0][0]

    def analyze_sentiment(self, text: str) -> str:
        positive = sum(text.count(word) for word in self.positive_words)
        negative = sum(text.count(word) for word in self.negative_words)
        if negative > positive + 1:
            return "negative"
        if positive > negative:
            return "positive"
        return "neutral"

    def detect_risk(self, text: str, sentiment: str) -> str:
        if any(word in text for word in self.risk_high_words):
            return "high"
        if any(word in text for word in self.risk_medium_words):
            return "medium"
        if sentiment == "negative":
            return "medium"
        return "low"

    def campus_related(self, text: str) -> bool:
        return any(word in text for word in self.campus_words)

    def importance_score(self, text: str, topic: str, sentiment: str, risk_level: str) -> float:
        score = 42.0
        if topic in {"教务", "后勤服务", "校车/交通", "讲座/比赛/通知"}:
            score += 12
        if sentiment == "negative":
            score += 8
        if risk_level == "medium":
            score += 12
        if risk_level == "high":
            score += 25
        if any(word in text for word in ["通知", "考试", "报名截止", "安全", "停电", "停水"]):
            score += 10
        return min(score, 100.0)

    def summarize(self, text: str, topic: str, sentiment: str, risk_level: str) -> str:
        clean = " ".join(text.replace("\n", " ").split())
        snippet = clean[:120]
        sentiment_label = {"positive": "正向", "neutral": "中性", "negative": "负向"}[sentiment]
        risk_label = {"low": "低风险", "medium": "中风险", "high": "高风险"}[risk_level]
        return f"{topic}相关内容，整体情感为{sentiment_label}，风险判断为{risk_label}。主要信息：{snippet}"

    def analyze(self, fused_text: str) -> dict[str, object]:
        topic = self.classify_topic(fused_text)
        sentiment = self.analyze_sentiment(fused_text)
        risk_level = self.detect_risk(fused_text, sentiment)
        importance = self.importance_score(fused_text, topic, sentiment, risk_level)
        return {
            "campus_related": self.campus_related(fused_text),
            "topic": topic,
            "sentiment": sentiment,
            "risk_level": risk_level,
            "importance_score": importance,
            "summary": self.summarize(fused_text, topic, sentiment, risk_level),
        }
