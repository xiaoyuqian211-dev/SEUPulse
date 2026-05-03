# Backend

FastAPI 后端负责离线数据导入、智能体流水线、SQLite 持久化和 API 输出。

## 启动

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 运行分析

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/pipeline/run
```

运行后会生成 SQLite 数据库：

```text
backend/seu_hotsearch.db
```

## 模块

- `services/data_loader.py`: 离线 JSONL 导入
- `services/preprocess.py`: 文本清洗和评论去重
- `services/ocr_service.py`: OCR 接口、MockOCR、RapidOCR、PaddleOCR 预留
- `services/vision_service.py`: 图像理解接口、MockVision、VLM 预留
- `services/text_analyzer.py`: 主题、情感、风险和摘要
- `services/fusion_service.py`: 图文融合
- `services/cluster_service.py`: TF-IDF 自动主题聚类和规则聚合 fallback
- `services/ranking_service.py`: 热度评分
- `services/report_service.py`: 日报摘要
- `services/evaluation_service.py`: 实验评估与对比分析
- `pipeline/pipeline_runner.py`: 一键离线流水线

## 主题聚类说明

Topic Mining Agent 优先使用 TF-IDF + KMeans 自动聚类：

- 聚类输入优先使用 `analysis.fused_text`
- 使用 `TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))`
- 使用 `KMeans(random_state=42)` 自动聚合相似帖子
- 聚类失败、数据太少或依赖缺失时自动回退到规则主题聚合

智能体流水线日志会显示实际使用的聚类方式，例如：

```text
TF-IDF 自动主题聚类完成，生成 5 个热点话题
```

或：

```text
帖子数量较少或聚类失败，已回退到规则主题聚合，生成 10 个热点话题
```

## 大模型摘要与处置建议 Agent

Report Generation Agent 会为每个热点生成：

- 话题摘要
- 热度原因分析
- 风险解释
- 建议关注部门
- 处置建议
- 关键词

默认使用 `MockLLMService`，无需 API key。

```powershell
$env:LLM_PROVIDER="mock"
```

未来可切换到远程大模型：

```powershell
$env:LLM_PROVIDER="api"
$env:LLM_API_BASE="https://your-llm-endpoint/v1/chat/completions"
$env:LLM_API_KEY="your_api_key_here"
$env:LLM_MODEL_NAME="your_model"
```

`hybrid` 模式下 API 未配置或调用失败会自动回退到 Mock LLM；`api` 模式下失败会返回明确错误。

## 真实大模型接入说明

默认模式：

```powershell
$env:LLM_PROVIDER="mock"
```

启用远程大模型 hybrid 模式：

```powershell
$env:LLM_PROVIDER="hybrid"
$env:LLM_API_BASE="https://api.deepseek.com"
$env:LLM_API_KEY="your_api_key_here"
$env:LLM_MODEL_NAME="deepseek-v4-flash"
$env:LLM_TIMEOUT_SECONDS="60"
$env:LLM_MAX_RETRIES="2"
$env:LLM_TEMPERATURE="0.3"
```

检查状态：

```text
GET /api/llm/status
```

测试调用：

```text
POST /api/llm/test
```

`hybrid` 模式下 API 调用失败会自动回退 Mock；`api` 模式下失败会返回明确错误。不要将 API Key 写入代码或提交到仓库。

## 实验评估模块

后端提供：

```text
GET /api/evaluation/summary
```

该接口基于当前离线分析结果生成：

- 仅按互动量排序 vs 综合热度排序
- 无多模态信息 vs 多模态增强
- 当前主题聚类方法与话题分布
- 情感与风险统计

如果尚未运行 pipeline，接口会返回“暂无评估结果，请先运行离线分析”，不会抛出 500。

## 可选：启用真实 OCR

默认情况下，系统使用 Mock OCR，保证无需额外依赖即可运行。Mock OCR 会优先读取图片同名 `.txt` 文件，并在没有 `.txt` 时按文件名关键词生成模拟结果。

如需启用真实 OCR，推荐优先使用 RapidOCR。`hybrid` 模式下会按以下顺序尝试：

```text
RapidOCR -> PaddleOCR -> MockOCR
```

安装可选依赖并启动：

```powershell
pip install -r requirements-ocr.txt
$env:ENABLE_REAL_OCR="true"
$env:OCR_PROVIDER="hybrid"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

可用模式：

```text
OCR_PROVIDER=mock    始终使用 Mock OCR
OCR_PROVIDER=hybrid  开启 ENABLE_REAL_OCR=true 时优先 RapidOCR，再尝试 PaddleOCR，失败后回退 Mock
OCR_PROVIDER=real    尝试真实 OCR，批处理内仍会用 Mock 兜底，避免环境问题中断流水线
```

真实 OCR 推荐使用 `.jpg`、`.jpeg`、`.png`、`.bmp`、`.webp` 图片。当前 mock 数据主要是 SVG 占位图，hybrid 模式下会自动走 Mock 兜底。OCR Agent 日志会显示来源统计，例如 `rapidocr / paddleocr / txt_sidecar / mock`。

生成 OCR 测试图片：

```powershell
cd data/images
python generate_ocr_samples.py
```

当前数据集中已经追加 3 条 `OCR测试` 帖子，分别指向：

```text
backend/data/images/ocr_library_notice.png
backend/data/images/ocr_canteen_price.png
backend/data/images/ocr_shuttle_notice.png
```

验证方式：

1. 运行 `POST /api/pipeline/run`。
2. 打开前端“帖子库”，查找 `OCR测试` 帖子。
3. 查看 OCR 识别结果。
4. 打开“智能体流水线”，查看 OCR Agent 的 `input_count / output_count / duration_ms`。

## 生成小规模模拟帖子库

新增脚本 `scripts/generate_mock_posts.py` 可离线生成 120 条高质量模拟校园社交媒体帖子，并在 `data/images/generated/` 下生成配套 PNG 图片和 OCR 测试图。该数据仅用于课程项目演示与算法验证，不包含真实个人信息，也不代表真实小红书舆情。

生成数据：

```powershell
python scripts/generate_mock_posts.py
```

输出文件：

```text
data/raw_notes_generated.jsonl
data/images/generated/
```

使用生成数据运行后端：

```powershell
$env:RAW_NOTES_PATH="data/raw_notes_generated.jsonl"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

也可以设置绝对路径：

```powershell
$env:RAW_NOTES_PATH="C:\Users\钱笑誉\Desktop\SRTP2\backend\data\raw_notes_generated.jsonl"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

注意：环境变量必须和启动后端在同一个 PowerShell 窗口中设置，修改后需要重启后端。如果已经在 `backend` 目录下，不要写 `backend/data/raw_notes_generated.jsonl`。可通过 `GET /api/dataset/source` 检查实际数据源和行数。

然后在前端点击“运行离线分析”，查看帖子库、热搜榜、实验评估和智能体流水线日志。默认不设置 `RAW_NOTES_PATH` 时，系统仍读取原始 `data/raw_notes.jsonl`。
