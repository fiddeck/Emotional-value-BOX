"""生成 16:9 作品封面 cover.png（1920x1080）。

用 PIL 绘制，中文字体走系统微软雅黑；不依赖任何设计软件。
注意：ImageDraw 不做 alpha 混合，半透明元素必须先画在独立图层再 alpha_composite，
否则导出 RGB 时半透明会被拉成纯白。
用法：python tools/make_cover.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cover.png"
W, H = 1920, 1080

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def gradient(w: int, h: int) -> Image.Image:
    col = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(col)
    top, bottom = (30, 20, 70), (86, 66, 182)
    for y in range(h):
        t = (y / max(1, h - 1)) ** 0.85
        d.point((0, y), (int(top[0] + (bottom[0] - top[0]) * t),
                         int(top[1] + (bottom[1] - top[1]) * t),
                         int(top[2] + (bottom[2] - top[2]) * t)))
    return col.resize((w, h), Image.BILINEAR).convert("RGBA")


def glow(size: tuple[int, int], center: tuple[int, int], radius: int,
         color: tuple[int, int, int], alpha: int) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(radius, 0, -8):
        a = int(alpha * (1 - i / radius) ** 2)
        d.ellipse([center[0] - i, center[1] - i, center[0] + i, center[1] + i],
                  fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(36))


def layer(size: tuple[int, int], draw_fn) -> Image.Image:
    l = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(l))
    return l


def main() -> int:
    base = gradient(W, H)
    base = Image.alpha_composite(base, glow((W, H), (1520, 260), 640, (150, 140, 255), 110))
    base = Image.alpha_composite(base, glow((W, H), (220, 980), 520, (255, 150, 90), 55))

    # ---- 半透明图形（独立图层合成） ----
    def shapes(d: ImageDraw.ImageDraw) -> None:
        # 右上角盲盒
        bx, by, bw = 1270, 170, 500
        d.rounded_rectangle([bx, by, bx + bw, by + bw], radius=78,
                            fill=(255, 255, 255, 38), outline=(255, 255, 255, 90), width=5)
        d.rounded_rectangle([bx + 46, by + bw - 104, bx + bw - 46, by + bw - 46], radius=26,
                            fill=(255, 255, 255, 60))
        # 左上角标签
        d.rounded_rectangle([120, 112, 566, 196], radius=42, fill=(255, 255, 255, 52))
        # 底部三条卖点
        x = 120
        for text, w in CHIPS:
            d.rounded_rectangle([x, 790, x + w, 882], radius=46,
                                fill=(255, 255, 255, 44), outline=(255, 255, 255, 84), width=3)
            x += w + 26

    base = Image.alpha_composite(base, layer((W, H), shapes))

    d = ImageDraw.Draw(base)

    # ---- 文本（不透明，最后画） ----
    d.text((343, 154), "支付宝小程序 · 千问 AI", font=font(FONT_REG, 42),
           fill=(255, 255, 255, 245), anchor="mm")
    d.text((1270 + 250, 170 + 250), "?", font=font(FONT_BOLD, 300),
           fill=(255, 255, 255, 240), anchor="mm")

    d.text((118, 268), "心屿盲盒", font=font(FONT_BOLD, 188), fill=(255, 255, 255, 255))
    d.text((124, 500), "情绪价值消费盲盒", font=font(FONT_BOLD, 90), fill=(203, 196, 255, 255))
    d.text((126, 636), "先接住情绪，再给一个小惊喜", font=font(FONT_REG, 56),
           fill=(255, 255, 255, 205))

    x = 120
    for text, w in CHIPS:
        d.text((x + w / 2, 836), text, font=font(FONT_REG, 40),
               fill=(255, 255, 255, 240), anchor="mm")
        x += w + 26

    d.text((126, 968), '独立功能检测入口：python agent.py --prompt "我今天很难过"',
           font=font(FONT_REG, 34), fill=(255, 255, 255, 160))

    base.convert("RGB").save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} {W}x{H} {OUT.stat().st_size} bytes")
    return 0


# 预计算 chip 宽度（与绘制时同字体）
_probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
_f = font(FONT_REG, 40)
CHIPS = [(t, int(_probe.textlength(t, font=_f)) + 72) for t in
         ("轻度郁闷 → 9.9 咖啡", "中度低落 → 一场电影", "重度内耗 → 专业疗愈")]


if __name__ == "__main__":
    raise SystemExit(main())
