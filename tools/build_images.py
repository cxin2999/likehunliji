#!/usr/bin/env python3
"""
从 myPhotos/wedding/ 生成网站所需的 WebP 图片（出行攻略图来自 myPhotos/）。

- 自动按 EXIF 方向摆正
- 将 Display P3 等广色域转成 sRGB，避免浏览器偏色
- 全部剥离 EXIF/GPS，保护隐私
- 统一裁切比例、轻微锐化、WebP 压缩
- 生成 OG 分享图与 favicon

用法：python3 tools/build_images.py
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageCms, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "myPhotos"
OUT = ROOT / "assets" / "images"
OUT.mkdir(parents=True, exist_ok=True)

# 封面在 9:16 画幅内相对 2:3 原图的放大倍数（1.0 = 整张原图，1.15 = 放大 15%）
COVER_ZOOM = 1.2

# 封面照片相对画幅向右平移的比例（0.03 = 右移 3%），用于让人物居中
COVER_SHIFT_X = 0.075

SRGB = ImageCms.createProfile("sRGB")

# 文件名 -> 源文件（wedding 目录编号 + 出行攻略）
FILES = {
    "2202": "wedding/_U6A2202.jpg",
    "2209": "wedding/_U6A2209.jpg",
    "2216": "wedding/_U6A2216.jpg",
    "2234": "wedding/_U6A2234.jpg",
    "2237": "wedding/_U6A2237.jpg",
    "2265": "wedding/_U6A2265.jpg",
    "2277": "wedding/_U6A2277.jpg",
    "2281": "wedding/_U6A2281.jpg",
    "2282": "wedding/_U6A2282.jpg",
    "2287": "wedding/_U6A2287.jpg",
    "2291": "wedding/_U6A2291.jpg",
    "2294": "wedding/_U6A2294.jpg",
    "2298": "wedding/_U6A2298.jpg",
    "2299": "wedding/_U6A2299.jpg",
    "2302": "wedding/_U6A2302.jpg",
    "2315": "wedding/_U6A2315.jpg",
    "2316": "wedding/_U6A2316.jpg",
    "2353": "wedding/_U6A2353.jpg",
    "2366": "wedding/_U6A2366.jpg",
    "2385": "wedding/_U6A2385.jpg",
    "2387": "wedding/_U6A2387.jpg",
    "2413": "wedding/_U6A2413.jpg",
    "2415": "wedding/_U6A2415.jpg",
    "2428": "wedding/_U6A2428.jpg",
    "2436": "wedding/_U6A2436.jpg",
    "2438": "wedding/_U6A2438.jpg",
    "2440": "wedding/_U6A2440.jpg",
    "2479": "wedding/_U6A2479.jpg",
    "travel": "Snipaste_2026-12-16_14-21-06.png",
}


def load(key: str) -> Image.Image:
    im = Image.open(SRC / FILES[key])
    # 必须先按 EXIF 摆正，再做色彩转换（色彩转换会丢掉 orientation 标记）
    im = ImageOps.exif_transpose(im)
    icc = im.info.get("icc_profile")
    if icc:
        try:
            src_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            desc = ImageCms.getProfileDescription(src_profile).strip().lower()
            if "srgb" not in desc:
                im = ImageCms.profileToProfile(
                    im, src_profile, SRGB, renderingIntent=0, outputMode="RGB"
                )
        except Exception:
            pass
    return im.convert("RGB")


def crop_ratio(im: Image.Image, ratio: float, anchor_y: float = 0.5) -> Image.Image:
    """按目标宽高比裁切；anchor_y 0=顶部 1=底部。"""
    w, h = im.size
    target_h = w / ratio
    if target_h <= h:
        top = int(round((h - target_h) * anchor_y))
        return im.crop((0, top, w, top + int(target_h)))
    target_w = h * ratio
    left = int(round((w - target_w) / 2))
    return im.crop((left, 0, left + int(target_w), h))


def finish(im: Image.Image, width: int, quality: int = 82) -> Image.Image:
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=0.7, percent=55, threshold=3))
    return im


def save_webp(im: Image.Image, name: str, quality: int = 82) -> None:
    path = OUT / name
    im.save(path, "WEBP", quality=quality, method=6)
    print(f"  {path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KB  {im.width}x{im.height}")


def build_cover(im: Image.Image, ratio: float, width: int, zoom: float = 1.0, shift_x: float = 0.0) -> Image.Image:
    """在封面画幅内放大原图；上下用影棚背景边缘像素补齐，避免裁掉两侧的手。"""
    scaled_w = round(width * zoom)
    photo = finish(im, scaled_w, 84)
    left = (photo.width - width) // 2 - round(width * shift_x)
    left = max(0, min(left, photo.width - width))
    photo = photo.crop((left, 0, left + width, photo.height))
    target_h = round(width / ratio)
    if photo.height > target_h:
        top = (photo.height - target_h) // 2
        photo = photo.crop((0, top, width, top + target_h))
    pad = max(0, (target_h - photo.height) // 2)
    bottom_h = max(0, target_h - pad - photo.height)
    canvas = Image.new("RGB", (width, target_h), "#ECECEC")

    if pad:
        top = im.crop((0, 0, im.width, 1)).resize((width, pad), Image.LANCZOS)
        canvas.paste(top, (0, 0))
    canvas.paste(photo, (0, pad))
    if bottom_h:
        bottom = im.crop((0, im.height - 1, im.width, im.height)).resize((width, bottom_h), Image.LANCZOS)
        canvas.paste(bottom, (0, pad + photo.height))
    return canvas


def build() -> None:
    print("封面 / cover")
    cover_src = load("2291")
    cover = build_cover(cover_src, 55 / 96, 1200, COVER_ZOOM, COVER_SHIFT_X)
    save_webp(cover, "cover.webp", 84)
    save_webp(finish(build_cover(cover_src, 55 / 96, 1200, COVER_ZOOM, COVER_SHIFT_X), 640), "cover-640.webp", 82)

    print("轮播 / carousel")
    carousel = [
        ("2277", 0.50),
        ("2287", 0.50),
        ("2385", 0.50),
        ("2415", 0.50),
        ("2440", 0.50),
    ]
    for i, (key, ay) in enumerate(carousel, 1):
        im = finish(crop_ratio(load(key), 4 / 3, ay), 1200, 82)
        save_webp(im, f"carousel-{i}.webp", 82)

    print("轮播补充照片 / additional carousel photos")
    # (输出编号, key, 版式, anchor_y)，照片移出后保留其余照片的文件名
    story = [
        (2, "2202", "tall", 0.30),
        (3, "2216", "tall", 0.30),
        (4, "2281", "wide", 0.50),
        (5, "2282", "tall", 0.30),
        (6, "2294", "tall", 0.30),
        (8, "2291", "tall", 0.28),
        (9, "2315", "tall", 0.25),
        (10, "2316", "tall", 0.25),
        (11, "2234", "tall", 0.30),
        (12, "2237", "tall", 0.20),
        (13, "2366", "tall", 0.25),
        (14, "2413", "tall", 0.25),
        (15, "2438", "tall", 0.20),
    ]
    for i, key, kind, ay in story:
        ratio = 3 / 2 if kind == "wide" else 3 / 4
        width = 1000 if kind == "wide" else 720
        im = finish(crop_ratio(load(key), ratio, ay), width, 80)
        save_webp(im, f"story-{i:02d}.webp", 80)

    build_feature_photos()

    print("出行攻略 / travel")
    travel = finish(load("travel"), 1460, 86)
    save_webp(travel, "travel-guide.webp", 86)

    print("OG 分享图 / open graph")
    build_og(load("2291"))
    build_share_thumbnail()

    print("favicon")
    build_favicon()

    total = sum(p.stat().st_size for p in OUT.iterdir() if p.is_file())
    print(f"\n图片总体积：{total / 1024 / 1024:.2f} MB")


def build_feature_photos() -> None:
    print("日历与新人介绍 / calendar and portraits")
    for key, name, width in (
        ("2299", "time-wedding.webp", 800),
        ("2302", "portrait-groom.webp", 480),
        ("2265", "portrait-bride.webp", 480),
    ):
        photo = crop_ratio(load(key), 2 / 3)
        save_webp(finish(photo, width), name, 84)


def build_share_thumbnail() -> None:
    """方形卡片缩略图，突出两位新人的面部和花束。"""
    square = crop_ratio(load("2277"), 1)
    side = round(square.width * 0.82)
    left = (square.width - side) // 2
    top = round((square.height - side) * 0.16)
    thumbnail = finish(square.crop((left, top, left + side, top + side)), 480)
    path = OUT / "share-couple.jpg"
    thumbnail.save(path, "JPEG", quality=88, optimize=True)
    print(f"  {path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KB  480x480")


def build_og(cover_src: Image.Image) -> None:
    """左侧纸面文字 + 右侧照片的分栏分享卡，避免文字压脸。"""
    W, H = 1200, 630
    canvas = Image.new("RGB", (W, H), "#F8F6F1")
    photo = crop_ratio(cover_src, 600 / 630, 0.25).resize((600, 630), Image.LANCZOS)
    photo = ImageEnhance.Brightness(photo).enhance(0.95)
    canvas.paste(photo, (600, 0))

    d = ImageDraw.Draw(canvas)
    d.rectangle((597, 0, 600, H), fill="#E89C3C")

    serif = "/System/Library/Fonts/Supplemental/Bodoni 72.ttc"
    sans = "/System/Library/Fonts/PingFang.ttc"

    def font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
        try:
            return ImageFont.truetype(path, size, index=index)
        except Exception:
            return ImageFont.load_default()

    ink = "#2F2B25"
    ink2 = "#5C564C"
    gold = "#B0782C"

    d.text((76, 92), "WEDDING INVITATION", font=font(serif, 18), fill=gold)
    d.text((74, 164), "欢迎参加", font=font(sans, 62, 5), fill=ink)
    d.text((74, 246), "我们的婚礼", font=font(sans, 62, 5), fill=ink)
    d.line([(78, 356), (198, 356)], fill="#E89C3C", width=3)
    d.text((76, 392), "2027.01.23  ·  12:00", font=font(serif, 28), fill=ink)
    d.text((78, 446), "湖北省黄冈市武穴市下埒", font=font(sans, 22, 2), fill=ink2)
    d.text((78, 528), "陈鑫  &  孔露", font=font(sans, 26, 5), fill=ink)
    d.text((78, 580), "MADE WITH LOVE · 2027", font=font(serif, 9), fill="#948B7C")

    canvas.save(OUT / "og-cover.jpg", "JPEG", quality=89, optimize=True, progressive=True)
    print(f"  assets/images/og-cover.jpg  {(OUT / 'og-cover.jpg').stat().st_size / 1024:.0f} KB")


def build_favicon() -> None:
    size = 512
    im = Image.new("RGB", (size, size), "#E89C3C")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=110, fill="#E89C3C")
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Bodoni 72.ttc", 330)
    text = "W"
    box = d.textbbox((0, 0), text, font=font)
    w = box[2] - box[0]
    h = box[3] - box[1]
    d.text(((size - w) / 2 - box[0], (size - h) / 2 - box[1] - 10), text, font=font, fill="#FFFDF8")
    im.save(OUT / "favicon.png", "PNG", optimize=True)
    print(f"  assets/images/favicon.png  {(OUT / 'favicon.png').stat().st_size / 1024:.0f} KB")

    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#E89C3C"/>
  <text x="32" y="46" text-anchor="middle" font-family="Bodoni Moda, Didot, Georgia, serif"
        font-size="44" fill="#FFFDF8">W</text>
</svg>
"""
    (OUT / "favicon.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    build()
