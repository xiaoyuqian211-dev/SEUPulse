from pathlib import Path


SAMPLES = [
    ("ocr_library_notice.png", "九龙湖图书馆三楼今日暂停开放"),
    ("ocr_canteen_price.png", "梅园食堂 今日特价 13元"),
    ("ocr_shuttle_notice.png", "四牌楼校车临时调整班次"),
]


def find_font():
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return str(path)
    return None


def main() -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Pillow 未安装，请先运行: pip install pillow")
        return

    output_dir = Path(__file__).resolve().parent
    font_path = find_font()

    for filename, text in SAMPLES:
        image = Image.new("RGB", (900, 220), "white")
        draw = ImageDraw.Draw(image)
        if font_path:
            font = ImageFont.truetype(font_path, 48)
        else:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = max((900 - text_width) // 2, 24)
        y = max((220 - text_height) // 2, 24)
        draw.text((x, y), text, fill="black", font=font)
        image.save(output_dir / filename)
        print(f"generated {filename}: {text}")


if __name__ == "__main__":
    main()
