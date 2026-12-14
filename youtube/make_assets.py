#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
새비젼교회 유튜브 이미지 생성 스크립트
=========================================

만들어 주는 것
  1) 유튜브 채널 배너  : 2560 x 1440 PNG  (모바일 안전 영역 1546 x 423 안에 로고/교회명/부제)
  2) 주일설교 썸네일    : 1280 x 720  PNG  (제목·본문·날짜만 바꿔 매주 재사용)

사용 예
  python3 make_assets.py                        # 기본값으로 두 장 모두 생성
  python3 make_assets.py --only thumb \
      --title "은혜의 빛 가운데 걸어가라" \
      --passage "요한복음 8장 12절" \
      --date "2026. 12. 20" \
      --out downloads/새비젼교회_설교_썸네일_2026-12-20.png

  주일마다 바뀌는 값은 --title / --passage / --date 세 가지뿐입니다.
  배너는 --church, --tagline, --subtag 로 문구를 바꿀 수 있습니다.

필요한 것: Pillow, numpy, 한글 폰트(Noto Sans KR). 폰트 경로는 아래 FONT_* 상수에서 바꿉니다.
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# 경로 · 기본값
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]          # /workspace
LOGO_FULL = ROOT / "work/nvison/images/새비젼교회_로고_투명.png"   # 로고 + 워드마크
LOGO_SYMBOL = ROOT / "work/nvison/images/새비젼교회_심볼_투명.png"  # 십자가+비둘기만
FONT_SANS = "/workspace/workfonts/NotoSansKR-VF.ttf"

DEFAULT_BANNER_OUT = ROOT / "downloads/새비젼교회_유튜브_배너_2560x1440.png"
DEFAULT_THUMB_OUT = ROOT / "downloads/새비젼교회_설교_썸네일_1280x720.png"

CHURCH = "새비젼교회"
TAGLINE = "말씀과 은혜가 흐르는 공동체"
SUBTAG = "주일예배 온라인 중계"

THUMB_TITLE = "은혜의 빛 가운데 걸어가라"
THUMB_PASSAGE = "요한복음 8장 12절"
THUMB_DATE = "2026. 12. 13"
THUMB_KICKER = "주일설교"

# ----------------------------------------------------------------------------
# 색 (로고에서 추출: 네이비 #082854, 금빛 #F0B870 계열)
# ----------------------------------------------------------------------------
NAVY = (8, 40, 84)          # 로고 네이비
NAVY_INK = (18, 38, 66)     # 본문 텍스트용 짙은 네이비
NAVY_SOFT = (52, 72, 104)   # 보조 텍스트
GOLD = (198, 156, 86)       # 금색 라인·포인트
GOLD_DEEP = (166, 126, 62)  # 금색 텍스트(밝은 배경)
GOLD_LIGHT = (240, 184, 112)  # 로고 빛살 색
CREAM = (251, 246, 236)
CREAM_WARM = (246, 236, 216)


# ----------------------------------------------------------------------------
# 작은 도우미들
# ----------------------------------------------------------------------------
def _tone(hex_or_rgb):
    """'#RRGGBB' 또는 (r,g,b)를 (r,g,b) 튜플로."""
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(hex_or_rgb)


def font(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    """Noto Sans KR 가변폰트에서 원하는 굵기를 꺼낸다."""
    f = ImageFont.truetype(FONT_SANS, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def render_text(text, fnt, fill, tracking=0.0, pad=6):
    """자간(tracking)을 적용해 글자를 그린 뒤, 잉크 영역만 tight crop 한 RGBA 이미지로 돌려준다."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    widths = [probe.textlength(ch, font=fnt) for ch in text] if text else []
    total = sum(widths) + tracking * max(len(text) - 1, 0)
    asc, desc = fnt.getmetrics()
    w = int(math.ceil(total)) + pad * 2
    h = asc + desc + pad * 2
    img = Image.new("RGBA", (max(w, 1), max(h, 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = pad
    for ch, cw in zip(text, widths):
        d.text((x, pad), ch, font=fnt, fill=fill + (255,) if len(fill) == 3 else fill)
        x += cw + tracking
    box = img.getbbox()
    return img.crop(box) if box else img


def wrap_lines(text, fnt, max_w, tracking=0.0):
    """주어진 폭에 맞춰 어절 단위로 줄바꿈. (공백이 없는 한글도 글자 단위로 나눔)"""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))

    def width(t):
        return probe.textlength(t, font=fnt) + tracking * max(len(t) - 1, 0)

    if width(text) <= max_w:
        return [text]
    lines, cur = [], ""
    for word in text.split(" "):
        cand = (cur + " " + word).strip()
        if width(cand) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def paste_center(base: Image.Image, img: Image.Image, cx: float, cy: float, alpha=1.0):
    if alpha < 1.0:
        img = img.copy()
        a = img.getchannel("A").point(lambda v: int(v * alpha))
        img.putalpha(a)
    x = int(round(cx - img.width / 2))
    y = int(round(cy - img.height / 2))
    base.alpha_composite(img, (x, y))


def crop_ink(img: Image.Image) -> Image.Image:
    box = img.getbbox()
    return img.crop(box) if box else img


def load_symbol(light=False, height=None) -> Image.Image:
    """로고 심볼(십자가+비둘기+빛살). light=True 이면 네이비 부분을 흰색으로 바꾼다."""
    sym = Image.open(LOGO_SYMBOL).convert("RGBA")
    sym = crop_ink(sym)
    if light:
        arr = np.array(sym).astype(np.int16)
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
        navy = (b > r + 12) & (b > 60)           # 네이비 계열 픽셀
        arr[navy, 0] = 255
        arr[navy, 1] = 255
        arr[navy, 2] = 255
        sym = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    if height:
        w = int(round(sym.width * height / sym.height))
        sym = sym.resize((w, height), Image.LANCZOS)
    return sym


# ----------------------------------------------------------------------------
# 배경 만들기 (numpy)
# ----------------------------------------------------------------------------
def background(w, h, stops, glows=(), grain=2.0, vignette=None):
    """세로 그라데이션 + 부드러운 방사형 빛 + 미세한 종이 질감."""
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    positions = [s[0] for s in stops]
    colors = np.array([_tone(s[1]) for s in stops], dtype=np.float32)
    canvas = np.zeros((h, 1, 3), dtype=np.float32)
    for i in range(3):
        canvas[:, 0, i] = np.interp(ys[:, 0, 0], positions, colors[:, i])
    canvas = np.repeat(canvas, w, axis=1)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for cx, cy, radius, color, strength in glows:
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
        falloff = np.exp(-(dist ** 2) * 2.2).clip(0, 1) * strength
        target = np.array(_tone(color), dtype=np.float32)
        canvas = canvas * (1 - falloff[..., None]) + target * falloff[..., None]

    if vignette:
        color, strength = vignette
        dist = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        fall = (np.clip((dist - 0.55) / 1.1, 0, 1) ** 1.6) * strength
        target = np.array(_tone(color), dtype=np.float32)
        canvas = canvas * (1 - fall[..., None]) + target * fall[..., None]

    if grain:
        rng = np.random.default_rng(7)
        canvas += rng.normal(0, grain, (h, w, 1)).astype(np.float32)

    return Image.fromarray(canvas.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def soft_beams(size, beams, blur=90):
    """넓고 흐릿한 빛줄기 레이어. beams = [(x1,y1,x2,y2,width,color,alpha), ...]"""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x1, y1, x2, y2, bw, color, alpha in beams:
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * bw / 2, dx / ln * bw / 2
        d.polygon([(x1 + nx, y1 + ny), (x1 - nx, y1 - ny),
                   (x2 - nx, y2 - ny), (x2 + nx, y2 + ny)],
                  fill=_tone(color) + (int(alpha),))
    return layer.filter(ImageFilter.GaussianBlur(blur))


# ----------------------------------------------------------------------------
# 1) 유튜브 채널 배너 2560 x 1440
# ----------------------------------------------------------------------------
def make_banner(out_path, church=CHURCH, tagline=TAGLINE, subtag=SUBTAG):
    W, H = 2560, 1440
    cx, cy = W // 2, H // 2

    bg = background(
        W, H,
        stops=[(0.00, "#FEFDF9"), (0.40, "#FBF5EA"), (1.00, "#EFE1C9")],
        glows=[
            (cx, cy, 1180, "#FFFDF8", 0.55),      # 중앙 크림빛
            (cx, cy, 620, "#F7DFB4", 0.30),       # 로고 뒤 따뜻한 금빛
        ],
        grain=2.2,
        vignette=("#E6D3B4", 0.18),
    )
    # 아주 옅은 금빛 빛줄기 (오른쪽 위 → 왼쪽 아래)
    bg.alpha_composite(soft_beams(
        (W, H),
        [(W + 200, -300, W - 900, H + 200, 380, GOLD_LIGHT, 16),
         (W + 100, -200, W - 520, H + 260, 180, "#FFFFFF", 40)],
        blur=120,
    ))

    # --- 텍스트 블록 ------------------------------------------------------
    title = render_text(church, font(132, "Bold"), NAVY, tracking=10)
    tag = render_text(tagline, font(46, "Medium"), NAVY_SOFT, tracking=2)
    sub = render_text(subtag, font(33, "Regular"), GOLD_DEEP, tracking=7)

    rule_w, rule_h = 118, 4
    gap_title_rule = 32
    gap_rule_tag = 28
    gap_tag_sub = 20

    block_w = max(title.width, tag.width, sub.width, rule_w)
    block_h = (title.height + gap_title_rule + rule_h + gap_rule_tag
               + tag.height + gap_tag_sub + sub.height)

    # --- 심볼 + 세로 금선 -------------------------------------------------
    sym_h = 336
    sym = load_symbol(height=sym_h)
    gap = 78
    hair_h = int(block_h * 0.86)
    group_w = sym.width + gap + 2 + gap + block_w

    total_h = max(sym.height, hair_h, block_h)
    top = cy - total_h / 2

    x = cx - group_w / 2
    sym_y = int(cy - sym.height / 2)
    bg.alpha_composite(sym, (int(round(x)), sym_y))
    x += sym.width + gap

    # 세로 금선 (위아래로 옅어지는 그라데이션)
    hair_w = 2
    hair = Image.new("RGBA", (hair_w, hair_h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hair)
    for i in range(hair_h):
        t = i / max(hair_h - 1, 1)
        fade = min(1.0, math.sin(math.pi * t) ** 0.45)
        hd.line([(0, i), (hair_w - 1, i)], fill=(184, 146, 79, int(255 * fade)))
    bg.alpha_composite(hair, (int(round(x)), int(cy - hair_h / 2)))
    x += hair_w + gap

    # 텍스트 블록 세로 가운데 정렬, 왼쪽 정렬
    y = cy - block_h / 2
    bg.alpha_composite(title, (int(round(x)), int(round(y))))
    y += title.height + gap_title_rule
    rd = ImageDraw.Draw(bg)
    rd.rectangle([int(x), int(round(y)), int(x) + rule_w, int(round(y)) + rule_h - 1],
                 fill=GOLD + (235,))
    y += rule_h + gap_rule_tag
    bg.alpha_composite(tag, (int(round(x)), int(round(y))))
    y += tag.height + gap_tag_sub
    bg.alpha_composite(sub, (int(round(x)), int(round(y))))



    bg.convert("RGB").save(out_path, "PNG", optimize=True)
    _report_banner(out_path, cx, cy, group_w, total_h, x - block_w, block_w, block_h)
    return out_path


def _report_banner(path, cx, cy, group_w, total_h, block_x, block_w, block_h):
    safe = (cx - 773, cy - 211.5, cx + 773, cy + 211.5)
    left = cx - group_w / 2
    in_safe = (left >= safe[0] and left + group_w <= safe[2]
               and cy - total_h / 2 >= safe[1] and cy + total_h / 2 <= safe[3])
    print(f"[배너] {path}")
    print(f"       콘텐츠 폭 {group_w:.0f}px, 높이 {total_h:.0f}px")
    print(f"       모바일 안전영역(1546x423) 안에 들어감: {'예' if in_safe else '아니오'}"
          f" (좌우 여백 {(safe[2]-safe[0]-group_w)/2:.0f}px, 상하 여백 {(safe[3]-safe[1]-total_h)/2:.0f}px)")


# ----------------------------------------------------------------------------
# 2) 주일설교 썸네일 1280 x 720
# ----------------------------------------------------------------------------
def make_thumbnail(out_path, title=THUMB_TITLE, passage=THUMB_PASSAGE,
                   date=THUMB_DATE, kicker=THUMB_KICKER, church=CHURCH):
    W, H = 1280, 720

    bg = background(
        W, H,
        stops=[(0.00, "#0A1B33"), (0.55, "#0B2044"), (1.00, "#061428")],
        glows=[
            (1090, 120, 720, "#1D3E6E", 0.85),     # 오른쪽 위 푸른 빛
            (1130, 60, 420, GOLD_LIGHT, 0.55),     # 오른쪽 위 금빛
            (140, 660, 620, "#0A2A55", 0.5),
        ],
        grain=1.8,
        vignette=("#03101F", 0.45),
    )
    # 왼쪽 위 → 오른쪽 아래로 흐르는 빛줄기
    bg.alpha_composite(soft_beams(
        (W, H),
        [(1180, -160, 620, 760, 150, GOLD_LIGHT, 34),
         (1260, -60, 760, 720, 70, "#FFFFFF", 26),
         (1150, 40, 900, 700, 300, "#5C86C4", 22)],
        blur=70,
    ))

    # 오른쪽에 옅은 심볼 워터마크
    ghost = load_symbol(light=True, height=470)
    ga = ghost.copy()
    ga.putalpha(ga.getchannel("A").point(lambda v: int(v * 0.13)))
    bg.alpha_composite(ga, (int(1006 - ghost.width / 2), int(330 - ghost.height / 2)))

    # 상단 로고 + 교회명
    small = load_symbol(light=True, height=64)
    bg.alpha_composite(small, (72, 56))
    name = render_text(church, font(30, "SemiBold"), CREAM, tracking=5)
    bg.alpha_composite(name, (72 + small.width + 16, 56 + (small.height - name.height) // 2))

    # 금색 얇은 테두리
    d = ImageDraw.Draw(bg)
    d.rectangle([36, 36, W - 37, H - 37], outline=GOLD + (90,), width=1)

    # 키커 + 제목
    x0 = 72
    kick = render_text(kicker, font(30, "Medium"), GOLD_LIGHT, tracking=12)
    ky = 208
    d.line([x0, ky + kick.height // 2, x0 + 46, ky + kick.height // 2], fill=GOLD_LIGHT + (220,), width=2)
    bg.alpha_composite(kick, (x0 + 66, ky))

    tfont = font(92, "Bold")
    max_w = 760
    lines = wrap_lines(title, tfont, max_w, tracking=-2)
    if len(lines) > 2:                     # 너무 길면 조금 줄여 두 줄에 맞춘다
        tfont = font(80, "Bold")
        lines = wrap_lines(title, tfont, max_w, tracking=-2)[:2]

    ty = 282
    line_imgs = [render_text(l, tfont, CREAM, tracking=-2) for l in lines]
    line_step = int(tfont.size * 1.16)
    for i, li in enumerate(line_imgs):
        bg.alpha_composite(li, (x0, ty + i * line_step))
    ty += line_step * (len(line_imgs) - 1) + line_imgs[-1].height

    # 본문
    ty += 30
    d.rectangle([x0, ty, x0 + 92, ty + 3], fill=GOLD_LIGHT + (230,))
    ty += 24
    pas = render_text(passage, font(40, "Medium"), (233, 201, 143), tracking=2)
    bg.alpha_composite(pas, (x0, ty))

    # 날짜 (좌측 하단 — 유튜브 재생시간 배지는 우측 하단에 겹치므로 비워 둔다)
    dt = render_text(date + " 주일예배", font(28, "Regular"), (176, 192, 218), tracking=2)
    bg.alpha_composite(dt, (x0, H - 72 - dt.height))

    bg.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[썸네일] {out_path}  (제목 {len(lines)}줄: {lines})")
    return out_path


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="새비젼교회 유튜브 배너·설교 썸네일 생성")
    ap.add_argument("--only", choices=["banner", "thumb", "both"], default="both")
    ap.add_argument("--title", default=THUMB_TITLE, help="설교 제목")
    ap.add_argument("--passage", default=THUMB_PASSAGE, help="성경 본문")
    ap.add_argument("--date", default=THUMB_DATE, help="예: '2026. 12. 20' (뒤에 '주일예배'가 붙습니다)")
    ap.add_argument("--kicker", default=THUMB_KICKER, help="제목 위 작은 라벨")
    ap.add_argument("--church", default=CHURCH)
    ap.add_argument("--tagline", default=TAGLINE, help="배너 부제 1줄")
    ap.add_argument("--subtag", default=SUBTAG, help="배너 부제 2줄")
    ap.add_argument("--out", default=None, help="출력 파일(한 장만 만들 때)")
    ap.add_argument("--banner-out", default=str(DEFAULT_BANNER_OUT))
    ap.add_argument("--thumb-out", default=str(DEFAULT_THUMB_OUT))
    args = ap.parse_args()

    if args.only in ("banner", "both"):
        make_banner(args.out or args.banner_out, args.church, args.tagline, args.subtag)
    if args.only in ("thumb", "both"):
        make_thumbnail(args.out or args.thumb_out, args.title, args.passage, args.date,
                       args.kicker, args.church)


if __name__ == "__main__":
    main()
