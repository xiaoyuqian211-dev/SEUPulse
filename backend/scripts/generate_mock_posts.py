from __future__ import annotations

import json
import os
import random
import struct
import subprocess
import sys
import zlib
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    PIL_AVAILABLE = True
except Exception:
    Image = ImageDraw = ImageFont = None
    PIL_AVAILABLE = False


RANDOM_SEED = 20260503
POSTS_PER_THEME = 8
PLATFORM = "xiaohongshu"
BASE_TIME = datetime(2026, 5, 3, 20, 30, 0)

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
IMAGE_DIR = DATA_DIR / "images" / "generated"
OUTPUT_FILE = DATA_DIR / "raw_notes_generated.jsonl"

FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/simsun.ttc"),
]

GENERIC_COMMENTS = {
    "positive": [
        "这个我也觉得不错",
        "已经收藏了，准备去看看",
        "体验确实比之前顺一些",
        "希望能保持这个节奏",
        "对新生也挺友好",
    ],
    "neutral": [
        "有人知道具体时间吗",
        "蹲一个后续通知",
        "这个信息挺有用的",
        "我也看到类似情况",
        "可以再观察几天",
    ],
    "negative": [
        "希望能尽快优化一下",
        "最近同感的人挺多",
        "确实影响日常体验",
        "建议把处理进度说清楚",
        "高峰期最好有人引导",
    ],
    "risk": [
        "大家经过的时候注意安全",
        "这个最好尽快处理",
        "已经影响晚上通行了",
        "建议先做临时提醒",
        "希望相关部门关注一下",
    ],
}


THEMES: list[dict[str, Any]] = [
    {
        "theme": "食堂餐饮",
        "subtopics": [
            {
                "name": "排队",
                "mood": "negative",
                "image_kind": "menu",
                "titles": ["梅园中午排队又排到门口了", "午饭高峰的食堂队伍有点长"],
                "contents": [
                    "今天在梅园食堂等了二十多分钟，热门窗口前面一直在绕队，感觉高峰期可以再开一个临时窗口。",
                    "九龙湖下课后一起涌去食堂，排队和找座位都比较费时间，希望能看到更清楚的分流提示。",
                ],
                "comments": ["梅园真的中午最挤", "可以错峰但课程不允许", "窗口引导牌可以更明显"],
                "image_texts": ["梅园食堂 排队请有序", "午餐高峰 请按窗口排队"],
            },
            {
                "name": "新窗口",
                "mood": "positive",
                "image_kind": "menu",
                "titles": ["桃园新窗口今天试了一下", "梅园新开的套餐窗口还可以"],
                "contents": [
                    "桃园新窗口的套餐分量还可以，价格也比较稳，排队速度比想象中快，适合赶课前快速解决午饭。",
                    "梅园新窗口今天人不算多，菜品选择比之前多一点，整体体验算是近期食堂里的小惊喜。",
                ],
                "comments": ["价格能接受", "明天去试试", "希望晚一点也有"],
                "image_texts": ["桃园新窗口 今日套餐", "梅园食堂 今日特价 13元"],
            },
            {
                "name": "价格",
                "mood": "neutral",
                "image_kind": "menu",
                "titles": ["最近食堂价格大家感觉怎么样", "早餐窗口的价格牌更新了"],
                "contents": [
                    "这周早餐和简餐价格有些窗口更新了，整体还能接受，但希望价格牌能放在更明显的位置。",
                    "看到几个窗口贴了新的价格说明，想知道大家常去的窗口有没有变化，收藏一下方便之后对比。",
                ],
                "comments": ["价格牌确实要明显一点", "有些窗口没写清楚", "看具体菜品吧"],
                "image_texts": ["食堂价格公示 今日供应", "早餐窗口 价格更新"],
            },
        ],
    },
    {
        "theme": "宿舍生活",
        "subtopics": [
            {
                "name": "报修",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["宿舍报修进度有点慢", "水龙头报修还在等待中"],
                "contents": [
                    "宿舍水龙头这两天一直滴水，报修后还没看到进展，晚上比较影响休息，希望能有一个预计处理时间。",
                    "宿舍小问题积累起来也挺影响生活，报修系统能不能显示更明确的状态，比如已派单或预计上门时间。",
                ],
                "comments": ["工单状态确实看不太懂", "希望能快点安排", "同楼层也有人反馈"],
                "image_texts": ["宿舍报修 工单处理中", "后勤维修 请保持电话畅通"],
            },
            {
                "name": "公共空间",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["宿舍公共区域整理提醒", "自习室晚上人还挺多"],
                "contents": [
                    "宿舍区公共自习室晚上座位比较紧张，大家都在复习，建议临时增加一些开放空间。",
                    "楼下公告栏贴了公共区域整理提醒，主要是希望大家不要把快递和纸箱长期堆在走道里。",
                ],
                "comments": ["期末前真的座位紧张", "公共空间需要大家一起维护", "提醒挺及时的"],
                "image_texts": ["宿舍公共区域 请勿堆放杂物", "宿舍自习空间 开放提醒"],
            },
            {
                "name": "生活服务",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["宿舍区新加的便民点挺方便", "洗衣房排队情况比上周好多了"],
                "contents": [
                    "宿舍区便民服务点增加了常用小工具，借用流程比较简单，对临时需要剪刀和打气筒的人很友好。",
                    "这几天洗衣房排队明显缓了一点，机器状态贴出来之后，大家安排时间也方便不少。",
                ],
                "comments": ["这个功能很实用", "希望其他楼也能有", "状态提示确实有帮助"],
                "image_texts": ["宿舍便民服务点 开放中", "洗衣房设备状态公示"],
            },
        ],
    },
    {
        "theme": "图书馆自习",
        "subtopics": [
            {
                "name": "座位预约",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["图书馆座位预约真的太难了", "期末前图书馆座位有点抢手"],
                "contents": [
                    "最近九龙湖图书馆座位预约很紧张，早上稍微晚一点就没有连续时段了，自习需求明显上来了。",
                    "预约系统能看到空位但到场后有些座位没人，希望对长期占座的情况再加强提醒。",
                ],
                "comments": ["期末氛围已经来了", "占座问题确实头疼", "建议增加临时自习区"],
                "image_texts": ["图书馆座位预约 提醒", "自习空间紧张 请按时签到"],
            },
            {
                "name": "临时闭馆",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["看到图书馆三楼临时闭馆通知了", "图书馆部分区域今天调整开放"],
                "contents": [
                    "路过时看到九龙湖图书馆三楼今天临时暂停开放，准备去自习的同学可以提前换区域。",
                    "图书馆部分区域因维护调整开放时间，通知贴在入口处，建议大家预约前先看一下公告。",
                ],
                "comments": ["感谢提醒", "差点白跑一趟", "最好线上也同步一下"],
                "image_texts": ["九龙湖图书馆三楼今日暂停开放", "图书馆开放区域调整通知"],
            },
            {
                "name": "学习空间",
                "mood": "positive",
                "image_kind": "scenery",
                "titles": ["图书馆靠窗位置学习氛围很好", "今天在四牌楼图书馆自习效率不错"],
                "contents": [
                    "下午在图书馆靠窗位置看书，光线和安静程度都不错，适合连续写论文和整理笔记。",
                    "四牌楼图书馆今天人不算太满，找到了一个比较安静的角落，复习效率明显比宿舍高。",
                ],
                "comments": ["靠窗位置真的舒服", "自习氛围很重要", "收藏一个学习点"],
                "image_texts": ["图书馆自习空间", "窗边自习位 安静学习"],
            },
        ],
    },
    {
        "theme": "教务选课",
        "subtopics": [
            {
                "name": "系统卡顿",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["选课系统又有点卡", "补退选入口今天不太顺"],
                "contents": [
                    "补退选开始后系统加载比较慢，刷新几次才进去，热门课名额变化也很快，希望后续能优化高峰访问。",
                    "选课页面偶尔会停在加载状态，大家如果要调整课程最好提前准备备选方案，不要卡在最后几分钟。",
                ],
                "comments": ["每次选课都像抢票", "备选课真的要准备", "希望服务器稳一点"],
                "image_texts": ["教务系统 选课入口", "补退选时间安排"],
            },
            {
                "name": "课程信息",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["某门通识课信息更新了", "课程容量好像有调整"],
                "contents": [
                    "看到某门通识课的上课地点和容量有更新，已经选上的同学可以再确认一下课表，避免跑错教学楼。",
                    "有课程备注更新了考核方式，建议选课前把课程说明再看一遍，别只看课名和时间。",
                ],
                "comments": ["课程备注真的容易漏看", "感谢提醒", "地点变化要注意"],
                "image_texts": ["课程信息更新 请查看课表", "通识课容量调整提醒"],
            },
            {
                "name": "成绩复核",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["成绩复核流程有人走过吗", "教务通知里有成绩复核时间"],
                "contents": [
                    "看到教务通知里写了成绩复核时间和申请方式，想问下流程大概多久能反馈，准备先整理材料。",
                    "成绩复核入口已经开放，页面说明比较细，但不同课程材料要求可能不一样，大家记得看清楚。",
                ],
                "comments": ["按通知准备就行", "学院要求可能不一样", "蹲一个经验分享"],
                "image_texts": ["成绩复核申请 时间提醒", "教务处通知 成绩复核"],
            },
        ],
    },
    {
        "theme": "考试安排",
        "subtopics": [
            {
                "name": "考场查询",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["考试周考场信息出来了", "记得提前查考试地点"],
                "contents": [
                    "考试安排已经能查到，部分课程在不同教学楼，建议大家提前确认路线和时间，尤其是跨校区同学。",
                    "考场查询入口开放了，最好把考试时间截图保存一下，避免当天临时找不到页面。",
                ],
                "comments": ["已经截图了", "跨校区真的要提前", "别忘了带证件"],
                "image_texts": ["考试安排 考场查询开放", "期末考试 请提前确认地点"],
            },
            {
                "name": "复习节奏",
                "mood": "negative",
                "image_kind": "poster",
                "titles": ["三门考试挤在两天有点顶", "考试周安排有点密集"],
                "contents": [
                    "这次几门课考试时间挨得比较近，复习压力明显上来了，只能把重点和错题先排优先级。",
                    "同一周里实验报告和考试撞在一起，时间管理有点紧，希望之后课程安排能尽量错开。",
                ],
                "comments": ["我也是两天三门", "先稳住重点", "希望安排能更均衡"],
                "image_texts": ["期末复习计划", "考试周 时间安排"],
            },
            {
                "name": "考试提醒",
                "mood": "positive",
                "image_kind": "notice",
                "titles": ["这个考试提醒整理得挺清楚", "学院发的考试注意事项有用"],
                "contents": [
                    "学院通知把考试证件、入场时间和诚信提醒列得很清楚，转给还没看的同学，避免遗漏。",
                    "考试注意事项里写了迟到规则和材料要求，建议大家考前一天就把东西放进包里。",
                ],
                "comments": ["这个提醒很需要", "已转发给室友", "证件别忘了"],
                "image_texts": ["考试注意事项 请提前准备", "诚信考试 温馨提醒"],
            },
        ],
    },
    {
        "theme": "校车交通",
        "subtopics": [
            {
                "name": "排队拥挤",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["四牌楼回九龙湖的校车又排了好久", "晚高峰校车队伍有点长"],
                "contents": [
                    "今天从四牌楼回九龙湖，校车站排队时间比预期长，赶晚课的同学比较焦虑，希望高峰班次能更明确。",
                    "校车晚高峰人很多，队伍一直排到站牌后面，建议临时增加引导或者提示下一班车预计时间。",
                ],
                "comments": ["晚高峰确实挤", "预计到站时间很重要", "希望班次更密一点"],
                "image_texts": ["四牌楼校车站 排队提醒", "校车高峰 请有序候车"],
            },
            {
                "name": "班次调整",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["校车班次临时调整注意一下", "看到四牌楼校车调整通知了"],
                "contents": [
                    "站点贴了校车班次临时调整通知，最近要跨校区上课的同学最好提前看一下时间。",
                    "四牌楼到九龙湖部分班次有调整，通知写得比较简短，建议出门前再确认一遍。",
                ],
                "comments": ["感谢提醒", "差点按旧时间去等", "线上同步会更方便"],
                "image_texts": ["四牌楼校车临时调整班次", "九龙湖校车 时刻调整"],
            },
            {
                "name": "骑行通勤",
                "mood": "positive",
                "image_kind": "scenery",
                "titles": ["今天骑车去教学楼还挺舒服", "早上通勤路上风景不错"],
                "contents": [
                    "早上从宿舍区骑到教学楼，路上不算拥挤，天气也刚好，感觉比挤校车轻松一点。",
                    "九龙湖校区早上骑行体验不错，路边树荫很舒服，就是转弯处还是要注意行人。",
                ],
                "comments": ["早上骑车很治愈", "安全第一", "路况好的时候很方便"],
                "image_texts": ["校园骑行通勤", "九龙湖清晨通勤"],
            },
        ],
    },
    {
        "theme": "后勤维修",
        "subtopics": [
            {
                "name": "设施报修",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["教学楼洗手间门锁需要修一下", "公共设施报修反馈"],
                "contents": [
                    "教学楼某层洗手间门锁松了好几天，已经有人报修，希望能尽快处理，避免影响正常使用。",
                    "公共区域的小设施问题如果能集中处理会好很多，现在大家反馈渠道比较分散。",
                ],
                "comments": ["这个确实该修", "最好有统一反馈入口", "希望尽快处理"],
                "image_texts": ["后勤维修 工单受理", "公共设施 报修提醒"],
            },
            {
                "name": "照明",
                "mood": "risk",
                "image_kind": "notice",
                "titles": ["宿舍楼道灯坏了晚上有点暗", "教学楼旁边有段路灯不太亮"],
                "contents": [
                    "宿舍楼道有几盏灯最近不亮，晚上回去会觉得有点暗，建议先贴个提醒并尽快检修。",
                    "教学楼旁边一段路灯亮度不够，雨天走路更要小心，希望能安排检查。",
                ],
                "comments": ["晚上真的要注意", "这个有安全隐患", "建议先临时提醒"],
                "image_texts": ["照明维修 请注意通行", "楼道灯检修提醒"],
            },
            {
                "name": "服务响应",
                "mood": "neutral",
                "image_kind": "poster",
                "titles": ["后勤服务反馈入口整理", "维修进度能不能更透明"],
                "contents": [
                    "整理了一下后勤报修和服务反馈入口，宿舍、教学楼和公共区域好像不是同一个渠道。",
                    "如果维修进度能在页面上显示预计时间，大家就不用反复问楼管或工作人员了。",
                ],
                "comments": ["入口确实有点分散", "透明一点会少很多误会", "收藏了"],
                "image_texts": ["后勤服务 反馈入口", "维修进度 查询提醒"],
            },
        ],
    },
    {
        "theme": "体育馆预约",
        "subtopics": [
            {
                "name": "场地预约",
                "mood": "negative",
                "image_kind": "notice",
                "titles": ["体育馆羽毛球场太难约了", "晚上场地预约秒没"],
                "contents": [
                    "体育馆晚上羽毛球场地基本一开放就没了，想固定锻炼的人比较难安排时间。",
                    "预约页面刷新后热门时段很快满，希望能增加候补或取消后自动提醒功能。",
                ],
                "comments": ["羽毛球真的难约", "候补提醒很需要", "只能约早一点的时段"],
                "image_texts": ["体育馆场地预约", "羽毛球场 开放时段"],
            },
            {
                "name": "开放时间",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["体育馆预约时间好像调整了", "运动场馆开放提醒"],
                "contents": [
                    "看到体育馆预约时间有调整，准备晚上去运动的同学可以先看一下最新公告。",
                    "体育馆部分场地本周维护，开放时间和入口有变化，别按旧路线跑空。",
                ],
                "comments": ["感谢提醒", "最好系统里也同步", "维护信息要提前发"],
                "image_texts": ["体育馆预约时间调整通知", "运动场馆维护提醒"],
            },
            {
                "name": "运动打卡",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["下课后去体育馆跑步很解压", "今天的操场风很舒服"],
                "contents": [
                    "晚上去体育馆跑了几圈，学习压力大的时候动一动确实舒服，场地秩序也不错。",
                    "操场今天人不算太多，散步和慢跑都很适合，给自己留一点运动时间挺重要。",
                ],
                "comments": ["运动确实解压", "明天也去跑", "操场晚风很舒服"],
                "image_texts": ["体育馆运动打卡", "校园跑步 晚间锻炼"],
            },
        ],
    },
    {
        "theme": "校园活动",
        "subtopics": [
            {
                "name": "社团活动",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["这周社团活动还挺多", "院里的趣味运动会报名开始了"],
                "contents": [
                    "这周校园活动安排很满，社团展示、趣味运动会和志愿服务都有，适合想认识新朋友的同学。",
                    "院里的趣味运动会开始报名了，项目不算难，感觉适合班级一起参加放松一下。",
                ],
                "comments": ["报名链接在哪里", "适合期末前放松", "想拉室友一起去"],
                "image_texts": ["校园趣味运动会 报名中", "社团活动周 欢迎参与"],
            },
            {
                "name": "志愿服务",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["校园志愿服务招募中", "周末志愿活动有人一起吗"],
                "contents": [
                    "看到周末有校园志愿服务招募，时间不算长，主要是协助活动引导和场地整理。",
                    "志愿活动地点在九龙湖校区，报名要求写得比较清楚，有兴趣的可以看看通知。",
                ],
                "comments": ["这个活动挺有意义", "时间合适就去", "报名截止什么时候"],
                "image_texts": ["校园志愿服务 招募中", "周末志愿活动 九龙湖"],
            },
            {
                "name": "活动体验",
                "mood": "neutral",
                "image_kind": "poster",
                "titles": ["活动签到排队可以再优化", "校园活动现场人气挺高"],
                "contents": [
                    "今天活动现场人很多，内容不错，但签到队伍有点长，建议下次分时段或者增加入口。",
                    "校园活动氛围很好，现场引导也比较清楚，就是高峰时段领取材料稍微慢一点。",
                ],
                "comments": ["现场确实热闹", "签到可以多开一个点", "整体体验还不错"],
                "image_texts": ["校园活动 签到处", "学生社团展示活动"],
            },
        ],
    },
    {
        "theme": "讲座比赛",
        "subtopics": [
            {
                "name": "学术讲座",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["这个人工智能讲座感觉值得听", "周五晚上的学术讲座收藏了"],
                "contents": [
                    "看到一个人工智能方向的学术讲座，主题和多模态模型有关，时间在周五晚上，感觉挺适合相关方向同学。",
                    "学院讲座海报信息比较全，地点和报名方式都写了，准备和同学一起去听一下。",
                ],
                "comments": ["这个方向挺热门", "已收藏", "希望有回放"],
                "image_texts": ["人工智能学术讲座 周五 19:00", "多模态模型专题讲座"],
            },
            {
                "name": "比赛报名",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["校园摄影比赛报名中", "这个创新比赛可以组队看看"],
                "contents": [
                    "校园摄影比赛开始报名了，主题是校园生活和学习瞬间，喜欢拍照的同学可以试试。",
                    "创新比赛通知里写了组队要求和提交时间，感觉适合作为课程项目的延伸练习。",
                ],
                "comments": ["摄影比赛挺适合记录校园", "组队还缺人吗", "截止时间要注意"],
                "image_texts": ["校园摄影比赛 报名中", "创新实践比赛 组队报名"],
            },
            {
                "name": "通知传播",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["讲座通知转发一下", "比赛时间节点整理"],
                "contents": [
                    "把最近几个讲座和比赛时间整理了一下，主要是报名截止和材料提交节点，怕大家错过。",
                    "有些通知分散在不同学院页面，整理到一起后清楚很多，后续有变化再更新。",
                ],
                "comments": ["整理得很实用", "谢谢课代表式分享", "已收藏"],
                "image_texts": ["讲座比赛 时间节点", "校园通知 报名截止提醒"],
            },
        ],
    },
    {
        "theme": "校园风景",
        "subtopics": [
            {
                "name": "晚霞",
                "mood": "positive",
                "image_kind": "scenery",
                "titles": ["九龙湖今天的晚霞也太好看了", "下课路上被晚霞治愈"],
                "contents": [
                    "傍晚从教学楼出来刚好看到九龙湖晚霞，湖边颜色特别柔和，赶作业前被短暂治愈了一下。",
                    "今天的晚霞很适合拍照，很多同学都停下来打卡，校园里这种瞬间真的很加分。",
                ],
                "comments": ["今天颜色真的好看", "错过了，下次蹲", "校园风景太治愈"],
                "image_texts": ["九龙湖晚霞", "校园傍晚风景"],
            },
            {
                "name": "春日",
                "mood": "positive",
                "image_kind": "scenery",
                "titles": ["校园春日真的适合散步", "教学楼旁边的花开了"],
                "contents": [
                    "这两天校园里的树和花都很好看，午后散步一圈能缓解不少复习压力。",
                    "教学楼旁边的花开得很整齐，路过的人都在拍照，春天的校园氛围感很足。",
                ],
                "comments": ["适合拍照", "春天校园太美了", "午休散步安排"],
                "image_texts": ["校园春日", "教学楼旁 花开了"],
            },
            {
                "name": "打卡点",
                "mood": "neutral",
                "image_kind": "scenery",
                "titles": ["新发现一个安静打卡点", "九龙湖边这个角度不错"],
                "contents": [
                    "九龙湖边有个角度拍教学楼和湖面都不错，人也不算多，适合周末慢慢走一走。",
                    "分享一个校园打卡点，光线好的时候拍出来很干净，但大家拍照时别挡住通行。",
                ],
                "comments": ["收藏打卡点", "周末去看看", "注意不要堵路"],
                "image_texts": ["九龙湖打卡点", "校园风景分享"],
            },
        ],
    },
    {
        "theme": "学习压力",
        "subtopics": [
            {
                "name": "期末复习",
                "mood": "negative",
                "image_kind": "poster",
                "titles": ["期末复习进入拉扯期", "最近大家是不是都开始焦虑了"],
                "contents": [
                    "课程作业、实验报告和复习计划叠在一起，最近学习压力有点大，只能每天列一个小目标慢慢推进。",
                    "期末氛围越来越明显，图书馆和自习室都坐满了，希望大家别把作息完全打乱。",
                ],
                "comments": ["同款压力", "先把任务拆小一点", "作息真的要稳住"],
                "image_texts": ["期末复习计划", "学习任务清单"],
            },
            {
                "name": "小组作业",
                "mood": "neutral",
                "image_kind": "poster",
                "titles": ["小组作业沟通成本有点高", "课程项目进度提醒"],
                "contents": [
                    "小组作业快到截止时间了，大家进度不太一致，建议早点开会对齐分工和格式。",
                    "课程项目进入收尾阶段，文档、代码和展示材料最好分开检查，避免最后一天赶工。",
                ],
                "comments": ["小组协作确实要提前", "DDL 前最怕格式问题", "开会对齐很重要"],
                "image_texts": ["课程项目 进度提醒", "小组作业 分工确认"],
            },
            {
                "name": "心理调适",
                "mood": "positive",
                "image_kind": "poster",
                "titles": ["给最近压力大的同学一个提醒", "学习间隙也要休息一下"],
                "contents": [
                    "最近大家都很忙，但还是建议每天给自己留一点休息时间，散步、运动或者和朋友吃饭都可以。",
                    "看到学校有减压活动和咨询预约信息，压力比较大的同学可以主动了解一下，不用一个人硬扛。",
                ],
                "comments": ["这个提醒很需要", "休息也是效率的一部分", "希望大家都稳住"],
                "image_texts": ["学习减压 温馨提醒", "心理支持 预约咨询"],
            },
        ],
    },
    {
        "theme": "失物招领",
        "subtopics": [
            {
                "name": "校园卡",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["捡到一张校园卡已交服务台", "图书馆门口捡到校园卡"],
                "contents": [
                    "在图书馆门口捡到一张校园卡，已经交到服务台，没有拍个人信息，失主可以去问一下。",
                    "路过教学楼捡到校园卡，已交给楼内值班处，大家丢卡后可以先去附近服务台找找。",
                ],
                "comments": ["不发个人信息很稳妥", "希望失主看到", "好人一生平安"],
                "image_texts": ["失物招领 校园卡已交服务台", "捡到校园卡 请到服务台领取"],
            },
            {
                "name": "雨伞水杯",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["梅园附近捡到一把伞", "教学楼自习区有个水杯没人拿"],
                "contents": [
                    "梅园门口捡到一把深色雨伞，已经放到入口失物架，失主可以按时间去找。",
                    "教学楼自习区有个水杯放了一下午，已经交给值班处，没有拍特写避免暴露个人标识。",
                ],
                "comments": ["失物架很方便", "感谢提醒", "希望大家都能找回"],
                "image_texts": ["失物招领 雨伞", "教学楼失物暂存处"],
            },
            {
                "name": "耳机钥匙",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["操场边捡到钥匙串", "有人在校车站丢耳机吗"],
                "contents": [
                    "操场边捡到一串钥匙，已经交给附近值班人员，失主可以描述特征后领取。",
                    "校车站座位上看到一个耳机盒，已经交到站点工作人员处，没有发布细节图。",
                ],
                "comments": ["处理得很妥当", "希望失主快看到", "描述特征领取比较安全"],
                "image_texts": ["失物招领 钥匙已交值班处", "校车站失物暂存"],
            },
        ],
    },
    {
        "theme": "校园安全",
        "subtopics": [
            {
                "name": "雨天地滑",
                "mood": "risk",
                "image_kind": "notice",
                "titles": ["雨天路面有点滑，大家注意", "教学楼门口地面湿滑"],
                "contents": [
                    "今天下雨后教学楼门口有一段地面比较滑，已经看到有人差点滑倒，建议临时放置防滑提示。",
                    "雨天从食堂到宿舍的路上有些砖面比较滑，大家走路慢一点，最好避开积水位置。",
                ],
                "comments": ["今天确实很滑", "防滑垫可以安排一下", "大家慢点走"],
                "image_texts": ["雨天地滑 请注意安全", "教学楼入口 防滑提醒"],
            },
            {
                "name": "夜间照明",
                "mood": "risk",
                "image_kind": "notice",
                "titles": ["晚上这段路灯有点暗", "夜间回宿舍注意照明情况"],
                "contents": [
                    "宿舍区到教学楼之间有一段路晚上比较暗，尤其下雨天视线不好，建议检查照明或加临时提示。",
                    "夜间经过树林旁边那段路会觉得亮度不够，女生结伴走会更安心，也希望尽快维护路灯。",
                ],
                "comments": ["这类问题要尽快处理", "晚上确实会担心", "先结伴走比较稳妥"],
                "image_texts": ["夜间照明 请注意通行", "校园道路 照明检修"],
            },
            {
                "name": "秩序提醒",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["电动车停放还是要规范一下", "教学楼门口通道别堵住"],
                "contents": [
                    "教学楼门口电动车停放有时会占到通道，早高峰人多的时候不太方便通过，希望大家尽量停到划线区域。",
                    "部分路口高峰期人车混行比较明显，建议加一点临时引导，也提醒大家慢行。",
                ],
                "comments": ["通道确实要留出来", "规范停车方便大家", "高峰期慢一点"],
                "image_texts": ["电动车规范停放", "校园通道 请勿占用"],
            },
        ],
    },
    {
        "theme": "天气与通勤",
        "subtopics": [
            {
                "name": "降雨",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["明天早八可能要带伞", "这几天通勤记得看天气"],
                "contents": [
                    "天气预报说明天早上可能有雨，早八从宿舍到教学楼的同学记得带伞，路上预留一点时间。",
                    "最近天气变化比较快，跨校区通勤前最好看一下预报，别到校车站才发现下雨。",
                ],
                "comments": ["已把伞放包里", "雨天校车会更挤", "谢谢提醒"],
                "image_texts": ["天气提醒 明日有雨", "雨天通勤 请预留时间"],
            },
            {
                "name": "高温",
                "mood": "neutral",
                "image_kind": "notice",
                "titles": ["午后去教学楼有点晒", "这两天气温上来了"],
                "contents": [
                    "午后从宿舍走到教学楼有点晒，建议大家带水，路上尽量走树荫多的路线。",
                    "这两天气温上升明显，体育课和户外活动注意补水，别硬撑。",
                ],
                "comments": ["今天真的热", "带水很重要", "树荫路线收藏"],
                "image_texts": ["高温提醒 注意补水", "午后通勤 防晒补水"],
            },
            {
                "name": "大风",
                "mood": "risk",
                "image_kind": "notice",
                "titles": ["今天风有点大，骑车注意", "校道上落叶和小树枝比较多"],
                "contents": [
                    "今天风比较大，骑车经过开阔路段时会有点晃，建议慢一点，注意路面小树枝。",
                    "校道上有些落叶和小树枝，雨后可能更滑，通勤时别低头只看手机。",
                ],
                "comments": ["骑车要慢一点", "路面杂物需要清理", "安全第一"],
                "image_texts": ["大风天气 骑行慢行", "校道通勤 安全提醒"],
            },
        ],
    },
]


def chunk_text(text: str, size: int = 15) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size)] or [text]


def load_pillow_font(size: int):
    if not PIL_AVAILABLE:
        return None
    for font_path in FONT_CANDIDATES:
        if font_path.exists():
            try:
                return ImageFont.truetype(str(font_path), size)
            except Exception:
                continue
    return ImageFont.load_default()


def render_with_pillow(path: Path, text: str, kind: str, index: int) -> bool:
    if not PIL_AVAILABLE:
        return False

    palettes = {
        "notice": ((248, 250, 252), (37, 99, 235), (15, 23, 42)),
        "menu": ((255, 247, 237), (234, 88, 12), (67, 20, 7)),
        "poster": ((245, 243, 255), (124, 58, 237), (46, 16, 101)),
        "scenery": ((236, 253, 245), (5, 150, 105), (6, 78, 59)),
    }
    bg, accent, fg = palettes.get(kind, palettes["notice"])
    image = Image.new("RGB", (960, 540), bg)
    draw = ImageDraw.Draw(image)
    title_font = load_pillow_font(42)
    body_font = load_pillow_font(28)

    draw.rectangle((0, 0, 960, 86), fill=accent)
    draw.text((42, 24), "东南大学校园信息", fill=(255, 255, 255), font=body_font)
    draw.rounded_rectangle((42, 126, 918, 442), radius=20, fill=(255, 255, 255), outline=accent, width=3)

    y = 176
    for line in chunk_text(text, 14):
        draw.text((78, y), line, fill=fg, font=title_font)
        y += 58
    draw.text((78, 392), f"模拟素材 #{index:03d}", fill=(100, 116, 139), font=body_font)
    image.save(path)
    return True


def ps_single(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def render_with_powershell(path: Path, text: str, kind: str, index: int) -> bool:
    if os.name != "nt":
        return False

    palettes = {
        "notice": ((248, 250, 252), (37, 99, 235), (15, 23, 42)),
        "menu": ((255, 247, 237), (234, 88, 12), (67, 20, 7)),
        "poster": ((245, 243, 255), (124, 58, 237), (46, 16, 101)),
        "scenery": ((236, 253, 245), (5, 150, 105), (6, 78, 59)),
    }
    bg, accent, fg = palettes.get(kind, palettes["notice"])
    script = f"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$path = {ps_single(str(path))}
$text = {ps_single(text)}
$bitmap = [System.Drawing.Bitmap]::new(960, 540)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$graphics.Clear([System.Drawing.Color]::FromArgb(255, {bg[0]}, {bg[1]}, {bg[2]}))
$accent = [System.Drawing.Color]::FromArgb(255, {accent[0]}, {accent[1]}, {accent[2]})
$fg = [System.Drawing.Color]::FromArgb(255, {fg[0]}, {fg[1]}, {fg[2]})
$whiteBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::White)
$accentBrush = [System.Drawing.SolidBrush]::new($accent)
$fgBrush = [System.Drawing.SolidBrush]::new($fg)
$mutedBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(255, 100, 116, 139))
$pen = [System.Drawing.Pen]::new($accent, 3)
$fontFamilies = @("Microsoft YaHei", "SimHei", "SimSun", "Arial")
$titleFont = $null
$bodyFont = $null
foreach ($family in $fontFamilies) {{
    try {{
        $titleFont = [System.Drawing.Font]::new($family, 40, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
        $bodyFont = [System.Drawing.Font]::new($family, 28, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
        break
    }} catch {{}}
}}
if ($null -eq $titleFont) {{ $titleFont = [System.Drawing.SystemFonts]::DefaultFont }}
if ($null -eq $bodyFont) {{ $bodyFont = [System.Drawing.SystemFonts]::DefaultFont }}
$graphics.FillRectangle($accentBrush, 0, 0, 960, 86)
$graphics.DrawString("东南大学校园信息", $bodyFont, $whiteBrush, [System.Drawing.PointF]::new(42, 24))
$rect = [System.Drawing.RectangleF]::new(42, 126, 876, 316)
$graphics.FillRectangle([System.Drawing.Brushes]::White, $rect)
$graphics.DrawRectangle($pen, 42, 126, 876, 316)
$format = [System.Drawing.StringFormat]::new()
$format.Alignment = [System.Drawing.StringAlignment]::Near
$format.LineAlignment = [System.Drawing.StringAlignment]::Center
$graphics.DrawString($text, $titleFont, $fgBrush, [System.Drawing.RectangleF]::new(78, 154, 800, 210), $format)
$graphics.DrawString("模拟素材 #{index:03d}", $bodyFont, $mutedBrush, [System.Drawing.PointF]::new(78, 392))
$bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bitmap.Dispose()
"""
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return path.exists()
    except Exception:
        return False


def png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_plain_png(path: Path, rgb: tuple[int, int, int]) -> None:
    width, height = 960, 540
    row = b"\x00" + bytes(rgb) * width
    raw = row * height
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(raw))
    data += png_chunk(b"IEND", b"")
    path.write_bytes(data)


def render_image(path: Path, text: str, kind: str, index: int) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if render_with_pillow(path, text, kind, index):
        return "pillow"
    if render_with_powershell(path, text, kind, index):
        return "powershell"

    color = {
        "notice": (248, 250, 252),
        "menu": (255, 247, 237),
        "poster": (245, 243, 255),
        "scenery": (236, 253, 245),
    }.get(kind, (248, 250, 252))
    write_plain_png(path, color)
    return "plain_png_fallback"


def score_counts(mood: str, theme_index: int, local_index: int) -> tuple[int, int, int]:
    ranges = {
        "positive": (35, 180),
        "neutral": (25, 150),
        "negative": (70, 260),
        "risk": (90, 330),
    }
    low, high = ranges.get(mood, (30, 160))
    like_count = random.randint(low, high)
    if local_index == 0 and theme_index in {0, 2, 5, 6, 12, 14}:
        like_count += random.randint(120, 260)
    comment_count = max(1, int(like_count * random.uniform(0.07, 0.22)))
    collect_count = max(0, int(like_count * random.uniform(0.03, 0.16)))
    return like_count, comment_count, collect_count


def sample_comments(subtopic: dict[str, Any], mood: str) -> list[str]:
    pool = list(subtopic["comments"]) + GENERIC_COMMENTS.get(mood, GENERIC_COMMENTS["neutral"])
    return random.sample(pool, k=random.randint(2, min(5, len(pool))))


def publish_time() -> str:
    minutes = random.randint(0, 7 * 24 * 60 - 1)
    value = BASE_TIME - timedelta(minutes=minutes)
    return value.strftime("%Y-%m-%d %H:%M:%S")


def image_filename(note_id: str, subtopic: dict[str, Any], image_no: int) -> str:
    safe_kind = str(subtopic["image_kind"]).replace("/", "_")
    return f"{note_id}_{safe_kind}_{image_no}.png"


def build_posts() -> tuple[list[dict[str, Any]], list[dict[str, Any]], Counter[str]]:
    random.seed(RANDOM_SEED)
    posts: list[dict[str, Any]] = []
    image_specs: list[dict[str, Any]] = []
    theme_counts: Counter[str] = Counter()
    note_index = 1

    for theme_index, theme in enumerate(THEMES):
        for local_index in range(POSTS_PER_THEME):
            subtopic = theme["subtopics"][local_index % len(theme["subtopics"])]
            note_id = f"gen_{note_index:04d}"
            mood = str(subtopic.get("mood", "neutral"))
            title = random.choice(subtopic["titles"])
            if local_index in {3, 6}:
                title = f"{title}，有人同感吗"
            content = random.choice(subtopic["contents"])
            like_count, comment_count, collect_count = score_counts(mood, theme_index, local_index)

            images: list[str] = []
            should_attach_image = local_index in {0, 1} or random.random() < 0.35
            if should_attach_image:
                filename = image_filename(note_id, subtopic, 1)
                rel_path = f"backend/data/images/generated/{filename}"
                image_text = random.choice(subtopic["image_texts"])
                images.append(rel_path)
                image_specs.append(
                    {
                        "path": IMAGE_DIR / filename,
                        "text": image_text,
                        "kind": subtopic["image_kind"],
                    }
                )

                if local_index == 0 and theme_index % 4 == 0:
                    extra_filename = image_filename(note_id, subtopic, 2)
                    extra_rel_path = f"backend/data/images/generated/{extra_filename}"
                    images.append(extra_rel_path)
                    image_specs.append(
                        {
                            "path": IMAGE_DIR / extra_filename,
                            "text": f"{theme['theme']} {subtopic['name']} 现场提示",
                            "kind": subtopic["image_kind"],
                        }
                    )

            posts.append(
                {
                    "note_id": note_id,
                    "title": title,
                    "content": content,
                    "comments": sample_comments(subtopic, mood),
                    "images": images,
                    "like_count": like_count,
                    "comment_count": comment_count,
                    "collect_count": collect_count,
                    "publish_time": publish_time(),
                    "platform": PLATFORM,
                }
            )
            theme_counts[str(theme["theme"])] += 1
            note_index += 1

    return posts, image_specs, theme_counts


def validate_posts(posts: list[dict[str, Any]]) -> None:
    note_ids = [str(post["note_id"]) for post in posts]
    if len(note_ids) != len(set(note_ids)):
        raise ValueError("note_id is not unique")
    if len(posts) != len(THEMES) * POSTS_PER_THEME:
        raise ValueError(f"expected {len(THEMES) * POSTS_PER_THEME} posts, got {len(posts)}")

    for post in posts:
        if not post.get("title") or not post.get("content"):
            raise ValueError(f"{post.get('note_id')} has empty title/content")
        if not isinstance(post.get("comments"), list):
            raise ValueError(f"{post.get('note_id')} comments must be a list")
        datetime.strptime(str(post["publish_time"]), "%Y-%m-%d %H:%M:%S")
        for key in ("like_count", "comment_count", "collect_count"):
            if not isinstance(post.get(key), int) or post[key] < 0:
                raise ValueError(f"{post.get('note_id')} {key} must be a non-negative integer")
        for image in post.get("images") or []:
            image_path = PROJECT_ROOT / image
            if not image_path.exists():
                raise FileNotFoundError(f"image path does not exist: {image_path}")


def write_jsonl(posts: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="\n") as f:
        for post in posts:
            f.write(json.dumps(post, ensure_ascii=False, separators=(",", ":")) + "\n")


def main() -> int:
    posts, image_specs, theme_counts = build_posts()
    renderers: Counter[str] = Counter()

    for index, spec in enumerate(image_specs, start=1):
        renderer = render_image(spec["path"], spec["text"], spec["kind"], index)
        renderers[renderer] += 1

    validate_posts(posts)
    write_jsonl(posts)

    posts_with_images = sum(1 for post in posts if post["images"])
    line_count = sum(1 for _ in OUTPUT_FILE.open("r", encoding="utf-8"))

    print(f"Generated {len(posts)} posts")
    print(f"Line count: {line_count}")
    print(f"Generated {len(image_specs)} images")
    print(f"Posts with images: {posts_with_images}")
    print("Theme distribution:")
    for theme, count in theme_counts.items():
        print(f"  - {theme}: {count}")
    print("Image renderer:")
    for renderer, count in renderers.items():
        print(f"  - {renderer}: {count}")
    print(f"Output: {OUTPUT_FILE.resolve()}")

    if renderers.get("plain_png_fallback"):
        print("Warning: Some images were generated without rendered text because Pillow/System.Drawing was unavailable.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
