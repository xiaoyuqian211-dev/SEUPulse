# 基于多模态大模型智能体的东南大学热搜榜挖掘系统

这是一个可运行的本地原型项目。系统不做实时爬取，默认从 `backend/data/raw_notes.jsonl` 导入离线 mock 帖子数据，通过智能体式流水线完成 OCR、图像理解、文本分析、图文融合、主题挖掘、风险识别、热度排序和日报生成。

## 项目结构

```text
backend/
  app/
    api/              FastAPI 接口
    core/             配置与数据库连接
    models/           SQLAlchemy 数据表
    schemas/          Pydantic 输出结构
    services/         OCR、视觉、文本、聚类、排序、报告等服务
    pipeline/         一键离线流水线
    main.py
  data/
    raw_notes.jsonl   30 条离线 mock 数据
    images/           SVG 占位图和同名 OCR 文本
frontend/
  src/
    components/       通用组件
    pages/            热搜榜、详情、风险、流水线、日报页面
    services/         API 请求封装
    types/            TypeScript 类型
scripts/              PowerShell 启动脚本
```

## 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

后端地址：

- API: http://127.0.0.1:8000
- 文档: http://127.0.0.1:8000/docs

## 启动前端

```powershell
cd frontend
npm install
npm run dev
```

前端地址：

- http://127.0.0.1:5173

也可以使用脚本：

```powershell
.\scripts\run_backend.ps1
.\scripts\run_frontend.ps1
```

## 使用流程

1. 启动后端。
2. 启动前端。
3. 打开首页，点击“运行离线分析”。
4. 查看热搜榜、话题详情、风险舆情、智能体流水线日志和日报摘要。

## 主要接口

```text
GET  /api/health
POST /api/pipeline/run
GET  /api/hotlist?limit=10&category=食堂
GET  /api/topics/{topic_id}
GET  /api/risk-topics
GET  /api/summary/daily
GET  /api/notes?page=1&page_size=20
GET  /api/logs
```

## 热度评分

默认评分公式：

```text
Score = αE + βT + γS + δR + λM
```

默认权重位于 `backend/app/core/config.py`：

```text
E 互动热度: 0.35
T 时间新鲜度: 0.20
S 语义重要性: 0.20
R 风险/负面关注度: 0.15
M 多模态增益: 0.10
```

## 主题聚类说明

系统当前支持两种热点生成方式：

1. TF-IDF + KMeans 自动聚类
   - 基于图文融合文本 `fused_text`；
   - 使用中文友好的 char n-gram；
   - 自动发现相似帖子并组成热点话题；
   - 聚类数会根据帖子数量自动估计。

2. 规则主题聚合 fallback
   - 当数据量太少、`scikit-learn` 依赖缺失或聚类失败时自动启用；
   - 按单帖分析出的 `analysis.topic` 聚合；
   - 保证系统始终可以完成离线分析流程。

当前版本是轻量级语义聚类，适合本地原型演示。后续可以替换为 BGE、text2vec、sentence-transformers embedding + HDBSCAN 等更强的向量聚类方案。

## 大模型摘要与处置建议 Agent

系统新增 `Report Generation Agent`，用于为每个热点话题生成更自然的分析文本和处置建议。

当前默认使用 `MockLLMService`，无需 API key，即可根据热点主题、情感分布、风险等级和代表性帖子生成：

- 话题摘要
- 热度原因分析
- 风险解释
- 建议关注部门
- 处置建议
- 关键词

默认配置：

```powershell
$env:LLM_PROVIDER="mock"
```

未来可通过兼容 OpenAI 风格的远程服务接入真实大模型：

```powershell
$env:LLM_PROVIDER="api"
$env:LLM_API_BASE="https://your-llm-endpoint/v1/chat/completions"
$env:LLM_API_KEY="your_api_key_here"
$env:LLM_MODEL_NAME="your_model"
```

注意：默认不会启用 API 模式。`hybrid` 模式下远程大模型未配置或调用失败会自动回退到 Mock LLM；`api` 模式下失败会返回明确错误。

## 真实大模型接入说明

### 默认模式

系统默认使用本地 Mock LLM：

```powershell
$env:LLM_PROVIDER="mock"
```

无需 API Key，可以开箱运行。

### 启用真实远程大模型

PowerShell 示例：

```powershell
$env:LLM_PROVIDER="hybrid"
$env:LLM_API_BASE="https://api.deepseek.com"
$env:LLM_API_KEY="your_api_key_here"
$env:LLM_MODEL_NAME="deepseek-v4-flash"
$env:LLM_TIMEOUT_SECONDS="60"
$env:LLM_MAX_RETRIES="2"
$env:LLM_TEMPERATURE="0.3"
```

然后启动后端：

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 检查状态

```text
GET /api/llm/status
```

返回是否配置了 API Base、API Key 和模型名，不会返回完整 API Key。

### 测试调用

```text
POST /api/llm/test
```

示例请求体：

```json
{
  "topic_name": "图书馆座位预约",
  "category": "图书馆",
  "sample_text": "最近很多同学反馈图书馆座位预约困难，期末阶段自习空间紧张。"
}
```

### 运行完整流程

1. 打开前端首页。
2. 点击“运行离线分析”。
3. 查看热搜榜。
4. 打开话题详情页。
5. 确认生成方式显示为 `远程大模型生成` 或 `API 失败，已使用本地 Mock 兜底`。
6. 查看智能体流水线页 Report Generation Agent 日志。

### 注意事项

- 不要把 API Key 写进代码或提交到仓库。
- `hybrid` 模式下 API 失败会自动回退 Mock。
- `api` 模式下 API 失败会明确报错。
- 发送给大模型的数据会做长度限制和基本脱敏：每个热点最多发送 5 条代表性帖子，每条正文、OCR 文本和图像摘要都会截断，不发送本地绝对路径。

## 实验评估模块

系统提供“实验评估与对比分析”页面，用于支撑课程报告或答辩中的实验分析部分。

当前评估包括：

1. 仅按互动量排序 vs 综合热度排序
   - baseline 只使用点赞、评论、收藏；
   - proposed 使用当前系统综合热度分，融合互动、时间新鲜度、语义重要性、风险和多模态增益。

2. 无多模态信息 vs 多模态增强
   - 比较不考虑 OCR / 图像理解时的近似分数；
   - 统计包含图片证据和 OCR 证据的话题数量；
   - 展示多模态增强明显的话题。

3. 规则主题聚合 vs TF-IDF 自动聚类
   - 展示当前聚类方法、热点数量、平均帖子数、最大和最小热点；
   - TF-IDF 聚类失败时会自动回退规则聚合。

4. 情感与风险分布统计
   - 统计正向、中性、负向帖子数量；
   - 统计高风险、中风险、低风险话题数量；
   - 给出负向帖子比例。

接口：

```text
GET /api/evaluation/summary
```

## 可选：启用真实 OCR

默认情况下，系统使用 Mock OCR，保证无需额外依赖即可运行。

如果希望启用真实 OCR，推荐优先使用 RapidOCR。系统在 `hybrid` 模式下会按以下顺序尝试：

```text
RapidOCR -> PaddleOCR -> MockOCR
```

安装可选 OCR 依赖：

```powershell
cd backend
pip install -r requirements-ocr.txt
$env:ENABLE_REAL_OCR="true"
$env:OCR_PROVIDER="hybrid"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

也可以设置：

```powershell
$env:OCR_PROVIDER="mock"
```

或：

```powershell
$env:OCR_PROVIDER="real"
```

说明：

- `hybrid` 模式下，真实 OCR 优先使用 RapidOCR；RapidOCR 不可用或识别失败时尝试 PaddleOCR；仍失败时自动回退到 Mock OCR。
- `mock` 模式始终使用模拟 OCR。
- `real` 模式会尝试真实 OCR，当前流水线仍保留 Mock 兜底，避免 OCR 环境问题中断整批分析。
- 真实 OCR 推荐使用 `.jpg`、`.jpeg`、`.png`、`.bmp`、`.webp` 图片；当前 SVG 占位图会自动走 Mock fallback。
- OCR Agent 日志会显示来源统计，例如 `rapidocr / paddleocr / txt_sidecar / mock`。

生成 OCR 测试图片：

```powershell
cd backend/data/images
python generate_ocr_samples.py
```

脚本会生成：

```text
ocr_library_notice.png
ocr_canteen_price.png
ocr_shuttle_notice.png
```

如果 Pillow 未安装，脚本会提示 `pip install pillow`，不会影响后端启动。当前仓库已经包含这 3 张 PNG 样本和对应测试帖子。

验证真实 OCR 闭环：

1. 启动后端和前端。
2. 点击前端“运行离线分析”。
3. 打开“帖子库”，查找 `OCR测试` 开头的 3 条帖子。
4. 查看 OCR 识别结果。
5. 打开“智能体流水线”，查看 OCR Agent 的输入数量、输出数量和耗时。

## 后续扩展

接入 PaddleOCR：

- 已预留 `RapidOCRService`、`PaddleOCRService` 和 `HybridOCRService`。
- 安装 `backend/requirements-ocr.txt` 后，通过 `ENABLE_REAL_OCR=true` 和 `OCR_PROVIDER=hybrid` 启用。

接入真实视觉模型：

- 在 `backend/app/services/vision_service.py` 的 `VLMVisionService` 中接入 Qwen2.5-VL、MiniCPM-V、InternVL 或云端多模态模型 API。
- 保持输出字段 `scene / objects / image_type / event_type / sentiment_hint / summary` 不变，前端无需调整。

替换 PostgreSQL：

- 设置环境变量 `DATABASE_URL`，例如：

```powershell
$env:DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/seu_hotsearch"
```

- 安装对应驱动并引入 Alembic 做迁移管理。

接入真实爬虫数据入口：

- 保持爬虫输出为 JSONL 或写入 `notes` 表。
- 复用现有 `Data Loader Agent` 和后续 pipeline，不需要重写分析模块。

## 生成小规模模拟帖子库

项目提供离线模拟数据生成脚本，用于课程演示、实验评估和多模态流程验证。该数据集全部为模拟内容，不代表真实小红书舆情，不包含真实个人信息、手机号、学号、头像或个人主页。

生成数据：

```powershell
cd backend
python scripts/generate_mock_posts.py
```

脚本会生成：

```text
backend/data/raw_notes_generated.jsonl
backend/data/images/generated/
```

默认生成 120 条校园社交媒体风格帖子，覆盖食堂餐饮、宿舍生活、图书馆自习、教务选课、考试安排、校车交通、后勤维修、体育馆预约、校园活动、讲座比赛、校园风景、学习压力、失物招领、校园安全、天气与通勤等主题，并配套生成 PNG 图片和 OCR 测试图。

使用生成数据：

```powershell
cd backend
$env:RAW_NOTES_PATH="data/raw_notes_generated.jsonl"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

也可以使用绝对路径：

```powershell
$env:RAW_NOTES_PATH="C:\Users\钱笑誉\Desktop\SRTP2\backend\data\raw_notes_generated.jsonl"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

注意：

- 设置 `RAW_NOTES_PATH` 必须和启动后端在同一个 PowerShell 窗口；
- 修改 `RAW_NOTES_PATH` 后必须重启后端；
- 如果已经进入 `backend` 目录，不要写 `backend/data/raw_notes_generated.jsonl`，否则容易解析成错误路径；
- 可访问 `http://127.0.0.1:8000/api/dataset/source` 检查后端实际使用的数据源、文件是否存在和行数。

然后启动前端并点击“运行离线分析”：

```powershell
cd frontend
npm run dev
```

建议查看：

- 帖子库：确认 120 条模拟帖子和图片/OCR 内容已导入；
- 热搜榜：查看 TF-IDF 聚类后的热点话题；
- 实验评估：查看排序、多模态增益、聚类统计和风险统计；
- 智能体流水线：查看 Data Loader、OCR、Topic Mining 等 Agent 日志。

如需回到原始小数据集，关闭当前终端或清除环境变量：

```powershell
Remove-Item Env:RAW_NOTES_PATH
```

## GitHub 版运行说明

本项目是一个离线图文数据驱动的东南大学校园热点挖掘原型系统。系统不爬取真实小红书数据，默认使用本地模拟数据，支持离线帖子导入、OCR、图像理解接口、图文融合、TF-IDF 自动聚类、综合热度排序、DeepSeek / OpenAI-compatible 大模型摘要、风险舆情分析、实验评估和智能体流水线日志。

### 后端运行

PowerShell：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 前端运行

```powershell
cd frontend
npm install
npm run dev
```

### 可选：真实 OCR

默认不需要安装 OCR 扩展依赖。如需启用 RapidOCR / PaddleOCR：

```powershell
cd backend
.\.venv\Scripts\python -m pip install -r requirements-ocr.txt
$env:ENABLE_REAL_OCR="true"
$env:OCR_PROVIDER="hybrid"
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 可选：真实大模型

默认使用 `LLM_PROVIDER=mock`，无需 API Key。如需接入 DeepSeek 或其他 OpenAI-compatible 服务：

```powershell
$env:LLM_PROVIDER="hybrid"
$env:LLM_API_BASE="https://api.deepseek.com"
$env:LLM_API_KEY="your_api_key_here"
$env:LLM_MODEL_NAME="deepseek-v4-flash"
```

不要提交真实 API Key。推荐通过环境变量或本地 `.env` 配置；`.env` 已被 `.gitignore` 忽略，仓库只保留 `.env.example`。

### 生成模拟数据

```powershell
cd backend
python scripts/generate_mock_posts.py
$env:RAW_NOTES_PATH="data/raw_notes_generated.jsonl"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动前端后点击“运行离线分析”，即可查看帖子库、热搜榜、风险舆情、实验评估、日报摘要和智能体流水线。

### GitHub 注意事项

- 本仓库不包含真实小红书数据；
- 模拟数据仅用于课程项目演示和算法验证；
- 不要提交 `.env`、SQLite 数据库、`node_modules`、`.venv`、OCR 模型缓存或日志文件；
- 如果使用真实 API，请通过环境变量配置，不要把密钥写入代码、README、脚本或数据文件。
