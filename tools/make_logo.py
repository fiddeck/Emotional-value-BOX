"""生成 180x180 的作品 logo：品牌紫渐变 + 盲盒图标 + “心屿盲盒”字标。

4 倍超采样后缩小，保证文字与圆角边缘干净。
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "logo.png"
SIZE = 180
SS = 4
S = SIZE * SS

TOP = (156, 142, 255)        # 上浅
BOTTOM = (88, 72, 210)       # 下深（保证白字对比度）
PURPLE = (96, 79, 214)
WHITE = (255, 255, 255, 255)
FONT = r"C:\Windows\Fonts\msyhbd.ttc"

BRAND = "心屿盲盒"


def gradient(w: int, h: int) -> Image.Image:
    col = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(col)
    for y in range(h):
        t = (y / max(1, h - 1)) ** 0.9
        d.point((0, y), (int(TOP[0] + (BOTTOM[0] - TOP[0]) * t),
                         int(TOP[1] + (BOTTOM[1] - TOP[1]) * t),
                         int(TOP[2] + (BOTTOM[2] - TOP[2]) * t)))
    return col.resize((w, h), Image.BILINEAR).convert("RGBA")


def font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT, int(size))
    except OSError:
        return ImageFont.load_default()


def main() -> int:
    radius = int(S * 0.22)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=radius, fill=255)

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(gradient(S, S), (0, 0), mask)

    # 顶部柔光
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-S * 0.3, -S * 0.45, S * 0.65, S * 0.3],
                                 fill=(255, 255, 255, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.08))
    img = Image.alpha_composite(
        img, Image.composite(glow, Image.new("RGBA", (S, S), (0, 0, 0, 0)), mask))

    # 盒子投影
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [S * 0.335, S * 0.20, S * 0.665, S * 0.50], radius=int(S * 0.06),
        fill=(52, 38, 120, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(S * 0.028))
    img = Image.alpha_composite(img, shadow)

    # 白色盲盒
    box = [S * 0.345, S * 0.155, S * 0.655, S * 0.475]
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=int(S * 0.055), fill=WHITE)
    img = Image.alpha_composite(img, layer)

    # 盒盖分割线
    seam = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(seam).rounded_rectangle(
        [box[0] + S * 0.012, S * 0.222, box[2] - S * 0.012, S * 0.238],
        radius=int(S * 0.008), fill=(108, 92, 231, 70))
    img = Image.alpha_composite(img, seam)

    d = ImageDraw.Draw(img)
    d.text((S / 2, S * 0.325), "?", font=font(S * 0.20), fill=PURPLE, anchor="mm")

    # 字标：逐字绘制，手动加字距
    text_font = font(S * 0.163)
    gap = S * 0.012
    widths = [text_font.getlength(ch) for ch in BRAND]
    total = sum(widths) + gap * (len(BRAND) - 1)
    x = (S - total) / 2
    y = S * 0.705
    for ch, w in zip(BRAND, widths):
        d.text((x, y), ch, font=text_font, fill=WHITE, anchor="lm")
        x += w + gap

    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    img.save(OUT, "PNG", optimize=True)
    print("wrote", OUT, OUT.stat().st_size, "bytes", img.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
