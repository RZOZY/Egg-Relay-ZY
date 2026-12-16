"""生成 aistudio-api 的图标（.ico）：蓝紫渐变圆角方块 + 白色 AI 字样。

用 Pillow 现画，避免依赖外部素材。
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("aistudio.ico")
SIZE = 256


def rounded_gradient(size: int) -> Image.Image:
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(grad)
    top = (76, 110, 245)
    bottom = (138, 76, 245)
    for y in range(size):
        t = y / max(1, size - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=255
    )
    base.paste(grad, (0, 0), mask)
    return base


def load_font(px: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("arialbd.ttf", "seguisb.ttf", "segoeuib.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, px)
        except OSError:
            continue
    return ImageFont.load_default()


def main() -> int:
    img = rounded_gradient(SIZE)
    draw = ImageDraw.Draw(img)
    font = load_font(int(SIZE * 0.42))
    text = "AI"
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(
        ((SIZE - tw) / 2 - box[0], (SIZE - th) / 2 - box[1] - SIZE * 0.05),
        text,
        font=font,
        fill=(255, 255, 255, 255),
    )
    # 底部小圆点，暗示“在线”
    r = int(SIZE * 0.055)
    cx, cy = SIZE / 2, SIZE * 0.78
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 255, 180, 255))

    img.save(
        OUT,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"icon written: {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
