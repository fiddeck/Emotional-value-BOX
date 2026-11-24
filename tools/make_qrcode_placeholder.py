"""生成体验版二维码占位图 qrcode.png（正式二维码生成后直接覆盖同名文件）。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "qrcode.png"
S = 720
FONT = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_R = r"C:\Windows\Fonts\msyh.ttc"


def f(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT if bold else FONT_R, size)
    except OSError:
        return ImageFont.load_default()


img = Image.new("RGB", (S, S), (255, 255, 255))
d = ImageDraw.Draw(img)

# 四角定位框，暗示"这里放二维码"
m, c, t = 56, 92, 14
def box(x0, y0, x1, y1):
    d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], fill=(36, 27, 75))


for (x, y, dx, dy) in ((m, m, 1, 1), (S - m, m, -1, 1), (m, S - m, 1, -1), (S - m, S - m, -1, -1)):
    box(x, y, x + dx * c, y + dy * t)
    box(x, y, x + dx * t, y + dy * c)

d.text((S / 2, S / 2 - 60), "体验版二维码", font=f(52), fill=(36, 27, 75), anchor="mm")
d.text((S / 2, S / 2 + 10), "待生成", font=f(64), fill=(108, 92, 231), anchor="mm")
d.text((S / 2, S / 2 + 96), "生成后覆盖本文件同名图片", font=f(26, bold=False),
       fill=(138, 133, 166), anchor="mm")
d.text((S / 2, S - 96), "python agent.py --version 即可验证检测入口", font=f(22, bold=False),
       fill=(182, 177, 204), anchor="mm")

img.save(OUT, "PNG", optimize=True)
print("wrote", OUT, OUT.stat().st_size, "bytes")
