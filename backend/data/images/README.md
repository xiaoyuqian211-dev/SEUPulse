# Images

当前原型默认使用 SVG 占位图和同名 `.txt` 文件模拟 OCR 结果。

如果启用真实 OCR，建议把帖子图片替换为常见位图格式：

- `.jpg`
- `.jpeg`
- `.png`
- `.bmp`
- `.webp`

SVG 占位图通常不适合真实 OCR。系统在 hybrid 模式下会自动回退到 `MockOCRService`，继续读取同名 `.txt` 或根据文件名生成模拟 OCR 文本。

本目录还提供 3 张可用于真实 OCR 验证的 PNG 样本：

- `ocr_library_notice.png`: 九龙湖图书馆三楼今日暂停开放
- `ocr_canteen_price.png`: 梅园食堂 今日特价 13元
- `ocr_shuttle_notice.png`: 四牌楼校车临时调整班次

如需重新生成这些测试图片：

```powershell
cd backend/data/images
python generate_ocr_samples.py
```

脚本使用 Pillow 生成白底黑字图片。如果未安装 Pillow，会提示安装命令，不会影响主系统运行。
