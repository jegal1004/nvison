#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
새비젼교회 유튜브 이미지 — SVG 원본 생성기
==========================================

`editor.html`(브라우저 편집기)과 같은 디자인 토큰을 쓰는 **수정용 SVG 원본**을 만듭니다.
Figma · Canva · 일러스트레이터에서 열어 글자·색·위치를 직접 고칠 수 있도록,
글자는 <text>, 로고는 내장 PNG(image), 배경은 그라데이션으로 들어갑니다.

  python3 work/church-youtube/make_svg.py
      → work/church-youtube/banner_2560x1440.svg
      → work/church-youtube/thumbnail_1280x720.svg

  python3 work/church-youtube/make_svg.py --theme navy --church "새비젼교회"
      → 배너를 네이비 테마로, 교회명을 바꿔 저장 (--out 으로 경로 지정)

테마: 배너 cream | navy | white / 썸네일 navy | cream | emerald
"""

from __future__ import annotations

import argparse
import base64
import math
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOGO_PNG = HERE / "assets" / "logo_symbol.png"
FONT_PATH = "/workspace/workfonts/NotoSansKR-VF.ttf"

FONT_STACK = "'Noto Sans KR','Malgun Gothic','Apple SD Gothic Neo','Noto Sans CJK KR',sans-serif"

# ---------------------------------------------------------------------------
# 테마 (editor.html 과 같은 값)
# ---------------------------------------------------------------------------
THEMES = {
    "banner": {
        "cream": dict(
            bg=[(0, "#FEFDF9"), (0.40, "#FBF5EA"), (1, "#EFE1C9")],
            glows=[(.5, .5, .46, "#FFFDF8", .55), (.5, .5, .242, "#F7DFB4", .30)],
            beams=[(1.078, -.208, .648, 1.139, .264, "#F0B870", .063),
                   (1.039, -.139, .797, 1.181, .125, "#FFFFFF", .157)],
            vignette=("#E6D3B4", .18),
            ink="#0A2A56", sub="#34486A", accent="#C69C56", accentText="#A67E3E",
            logo="navy", blur=110,
        ),
        "navy": dict(
            bg=[(0, "#0B1F3D"), (0.5, "#0D2649"), (1, "#061226")],
            glows=[(.5, .52, .5, "#16345E", .55), (.85, .1, .3, "#F0B870", .26), (.14, .92, .44, "#06132A", .5)],
            beams=[(1.10, -.18, .55, 1.15, .14, "#F0B870", .11),
                   (1.12, -.06, .72, 1.10, .06, "#FFFFFF", .09)],
            vignette=("#03101F", .5),
            ink="#FBF6EC", sub="#C6D3E6", accent="#F0B870", accentText="#E7C892",
            logo="white", blur=110,
        ),
        "white": dict(
            bg=[(0, "#FFFFFF"), (0.55, "#FCFAF6"), (1, "#F2EEE6")],
            glows=[(.5, .46, .44, "#FFFFFF", .8), (.52, .5, .2, "#FCEFD8", .35)],
            beams=[(1.05, -.15, .72, 1.12, .16, "#FFFFFF", .35)],
            vignette=("#E9E3D6", .12),
            ink="#0B2447", sub="#495463", accent="#B98F4E", accentText="#96713B",
            logo="navy", blur=110,
        ),
    },
    "thumb": {
        "navy": dict(
            bg=[(0, "#0A1B33"), (0.55, "#0B2044"), (1, "#061428")],
            glows=[(.85, .17, .56, "#1D3E6E", .85), (.88, .08, .33, "#F0B870", .55), (.11, .92, .48, "#0A2A55", .5)],
            beams=[(.92, -.22, .48, 1.06, .21, "#F0B870", .13),
                   (.98, -.08, .59, 1.0, .10, "#FFFFFF", .10),
                   (.90, .06, .70, .97, .42, "#5C86C4", .086)],
            vignette=("#03101F", .45),
            ink="#FBF6EC", sub="#B0C0DA", accent="#F0B870", accentText="#E9C793",
            border="#C69C56", borderA=.35, ghost="white", ghostA=.13, logo="white", blur=70,
        ),
        "cream": dict(
            bg=[(0, "#FEFDF9"), (0.5, "#FBF4E8"), (1, "#EFE0C7")],
            glows=[(.5, .45, .5, "#FFFDF8", .6), (.86, .12, .3, "#F7DFB4", .35)],
            beams=[(.95, -.2, .55, 1.1, .2, "#FFFFFF", .3), (1.02, -.05, .62, 1.0, .1, "#F0B870", .05)],
            vignette=("#E4D2B5", .18),
            ink="#0A2A56", sub="#4A5A72", accent="#C69C56", accentText="#A67E3E",
            border="#C69C56", borderA=.45, ghost="navy", ghostA=.09, logo="navy", blur=70,
        ),
        "emerald": dict(
            bg=[(0, "#062720"), (0.55, "#0A3A2E"), (1, "#041A15")],
            glows=[(.85, .16, .55, "#1C6B52", .8), (.88, .07, .3, "#E8C892", .35), (.1, .92, .5, "#062A22", .6)],
            beams=[(.95, -.2, .5, 1.06, .2, "#E8C892", .12), (1.0, -.06, .6, 1.0, .1, "#FFFFFF", .08)],
            vignette=("#02110D", .5),
            ink="#F6F3E9", sub="#AFC7B9", accent="#DDB878", accentText="#E8C892",
            border="#DDB878", borderA=.3, ghost="white", ghostA=.10, logo="white", blur=70,
        ),
    },
}

GLOW_STOPS = [(0, 1), (0.153, .82), (0.255, .585), (0.357, .34), (0.434, .20), (0.51, .11), (0.612, .045), (0.714, .013)]


# ---------------------------------------------------------------------------
# 글꼴 도우미
# ---------------------------------------------------------------------------
def font(size: float, weight: str) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, int(round(size)))
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def line_width(text: str, f: ImageFont.FreeTypeFont, tracking: float) -> float:
    if not text:
        return 0.0
    w = sum(f.getlength(ch) for ch in text) + tracking * max(len(text) - 1, 0)
    return w


def line_ink(text: str, f: ImageFont.FreeTypeFont):
    """(ink_above_baseline, ink_below_baseline) — 글자 잉크의 기준선 위/아래 높이."""
    ascent = f.getmetrics()[0]
    x0, y0, x1, y1 = f.getbbox(text or "가")
    return ascent - y0, y1 - ascent


class Block:
    """여러 줄 텍스트 블록 — editor.html 의 textBlock() 과 같은 계산."""

    def __init__(self, lines, size, weight, tracking, line_factor=1.18):
        self.lines = lines
        self.size = size
        self.weight = weight
        self.tracking = tracking
        self.f = font(size, weight)
        asc = 0.0
        desc = 0.0
        wid = 0.0
        for ln in lines:
            a, d = line_ink(ln, self.f)
            asc = max(asc, a)
            desc = max(desc, d)
            wid = max(wid, line_width(ln, self.f, tracking))
        self.asc, self.desc, self.w = asc, desc, wid
        self.step = round(size * line_factor)
        self.h = (len(lines) - 1) * self.step + asc + desc


def wrap(text: str, max_w: float, size: float, weight: str, tracking: float):
    f = font(size, weight)
    out = []
    for para in str(text).split("\n"):
        words = [w for w in para.split() if w]
        if not words:
            out.append("")
            continue
        line = ""
        for w in words:
            cand = (line + " " + w) if line else w
            if line_width(cand, f, tracking) <= max_w:
                line = cand
                continue
            if line:
                out.append(line)
                line = ""
            if line_width(w, f, tracking) > max_w:
                chunk = ""
                for ch in w:
                    if chunk and line_width(chunk + ch, f, tracking) > max_w:
                        out.append(chunk)
                        chunk = ch
                    else:
                        chunk += ch
                line = chunk
            else:
                line = w
        if line or para == "":
            out.append(line)
    return out or [""]


def block(text, max_w, size, weight, tracking, line_factor=1.18) -> Block:
    return Block(wrap(text, max_w, size, weight, tracking), size, weight, tracking, line_factor)


# ---------------------------------------------------------------------------
# SVG 조각
# ---------------------------------------------------------------------------
def svg_text(text, x, baseline, blk: Block, fill, ident=None):
    attrs = [
        f'x="{x:.1f}"', f'y="{baseline:.1f}"',
        f'font-family="{FONT_STACK}"', f'font-size="{blk.size:.1f}"',
        f'font-weight="{blk.weight}"',
    ]
    if blk.tracking:
        attrs.append(f'letter-spacing="{blk.tracking:.2f}"')
    attrs.append(f'fill="{fill}"')
    if ident:
        attrs.insert(0, f'id="{ident}"')
    return f'<text {" ".join(attrs)} xml:space="preserve">{escape(text)}</text>'


def logo_data_uri(mode: str) -> str:
    img = Image.open(LOGO_PNG).convert("RGBA")
    if mode != "navy":
        import numpy as np
        arr = np.array(img).astype("int16")
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
        navy = (b > r + 12) & (b > 60) & (arr[..., 3] > 8)
        target = (255, 255, 255) if mode == "white" else (235, 205, 150)
        for i, v in enumerate(target):
            arr[..., i] = np.where(navy, v, arr[..., i])
        img = Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGBA")
    import io
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def background_defs(W, H, th):
    parts = []
    stops = "".join(f'<stop offset="{p}" stop-color="{c}"/>' for p, c in th["bg"])
    parts.append(f'<linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{H}">{stops}</linearGradient>')

    for i, (gx, gy, gr, color, alpha) in enumerate(th["glows"]):
        r = gr * W * 1.4
        st = "".join(f'<stop offset="{t:.4f}" stop-color="{color}" stop-opacity="{alpha * v:.4f}"/>' for t, v in GLOW_STOPS)
        parts.append(f'<radialGradient id="glow{i}" gradientUnits="userSpaceOnUse" '
                     f'cx="{gx * W:.1f}" cy="{gy * H:.1f}" r="{r:.1f}">{st}</radialGradient>')

    vc, va = th["vignette"]
    ds = [0, .55, .7, .85, 1, 1.15, 1.3, 1.45]
    st = []
    for d in ds:
        f = 0 if d <= .55 else min((d - .55) / 1.1, 1) ** 1.6
        st.append(f'<stop offset="{d / 1.45:.4f}" stop-color="{vc}" stop-opacity="{va * f:.4f}"/>')
    parts.append('<radialGradient id="vignette" gradientUnits="objectBoundingBox" cx="0.5" cy="0.5" r="0.6897">'
                 + "".join(st) + '</radialGradient>')

    for i, (x1, y1, x2, y2, bw, color, alpha) in enumerate(th["beams"]):
        gx1, gy1, gx2, gy2 = x1 * W, y1 * H, x2 * W, y2 * H
        parts.append(
            f'<linearGradient id="beam{i}" gradientUnits="userSpaceOnUse" x1="{gx1:.1f}" y1="{gy1:.1f}" x2="{gx2:.1f}" y2="{gy2:.1f}">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="0"/>'
            f'<stop offset="0.18" stop-color="{color}" stop-opacity="{alpha:.4f}"/>'
            f'<stop offset="0.7" stop-color="{color}" stop-opacity="{alpha * 0.75:.4f}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/>'
            f'</linearGradient>')
    parts.append(f'<filter id="beamBlur" x="-20%" y="-20%" width="140%" height="140%">'
                 f'<feGaussianBlur stdDeviation="{th["blur"]}"/></filter>')
    return "".join(parts)


def background_body(W, H, th):
    out = [f'<rect id="bg-base" x="0" y="0" width="{W}" height="{H}" fill="url(#bg)"/>']
    if th["beams"]:
        polys = []
        for i, (x1, y1, x2, y2, bw, color, alpha) in enumerate(th["beams"]):
            gx1, gy1, gx2, gy2, w = x1 * W, y1 * H, x2 * W, y2 * H, bw * H
            dx, dy = gx2 - gx1, gy2 - gy1
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln * w / 2, dx / ln * w / 2
            pts = [(gx1 + nx, gy1 + ny), (gx1 - nx, gy1 - ny), (gx2 - nx, gy2 - ny), (gx2 + nx, gy2 + ny)]
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            polys.append(f'<polygon points="{d}" fill="url(#beam{i})"/>')
        out.append('<g id="beams" filter="url(#beamBlur)">' + "".join(polys) + "</g>")
    for i, (gx, gy, gr, color, alpha) in enumerate(th["glows"]):
        r = gr * W * 1.4
        out.append(f'<g id="glow-{i}"><rect x="{gx * W - r:.1f}" y="{gy * H - r:.1f}" width="{2 * r:.1f}" height="{2 * r:.1f}" fill="url(#glow{i})"/></g>')
    out.append('<g id="vignette"><rect width="100%" height="100%" fill="url(#vignette)"/></g>')
    return "".join(out)


def svg_doc(W, H, title, defs, body):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
        f'  <title>{escape(title)}</title>\n'
        f'  <desc>새비젼교회 유튜브 이미지 — editor.html 과 같은 디자인. 글자는 text 요소라 Figma·일러스트레이터에서 수정할 수 있습니다.</desc>\n'
        f'  <defs>{defs}</defs>\n'
        f'{body}\n'
        '</svg>\n'
    )


# ---------------------------------------------------------------------------
# 1) 배너 2560×1440
# ---------------------------------------------------------------------------
LOGO_AR = 502 / 640


def build_banner(church="새비젼교회", tagline="말씀과 은혜가 흐르는 공동체",
                 subtag="주일예배 온라인 중계 · 오전 11시", theme="cream"):
    W, H = 2560, 1440
    cx, cy = W / 2, H / 2
    th = THEMES["banner"][theme]
    defs = background_defs(W, H, th)
    body = [f'<g id="background">{background_body(W, H, th)}</g>']

    # ---- 레이아웃: editor.html 과 같은 식으로 폭·높이에 맞춰 자동 축소 ----
    k = 1.0
    while k >= 0.42:
        title = block(church, 1120 * k, 132 * k, "Bold", 10 * k, 1.16)
        tag = block(tagline, 1120 * k, 46 * k, "Medium", 2 * k, 1.2) if tagline.strip() else None
        sub = block(subtag, 1120 * k, 33 * k, "Regular", 7 * k, 1.24) if subtag.strip() else None
        gap_title_rule, rule_h, gap_rule, gap_tag_sub = 32 * k, max(4 * k, 2), 26 * k, 18 * k
        rule_w = 118 * k
        block_w = max(title.w, rule_w, tag.w if tag else 0, sub.w if sub else 0)
        block_h = title.h + gap_title_rule + rule_h
        if tag:
            block_h += gap_rule + tag.h
        if sub:
            block_h += (gap_tag_sub if tag else gap_rule) + sub.h
        gap = 76 * k
        hair_w = max(2 * k, 1.4)
        sym_h = 336 * k
        sym_w = sym_h * LOGO_AR
        group_w = sym_w + gap + hair_w + gap + block_w
        if group_w <= 1436 and block_h <= 372:
            break
        k -= 0.03

    x = cx - group_w / 2
    body.append(f'<g id="logo"><image x="{x:.1f}" y="{cy - sym_h / 2:.1f}" width="{sym_w:.1f}" height="{sym_h:.1f}" '
                f'href="{logo_data_uri(th["logo"])}"/></g>')
    x += sym_w + gap

    # 세로 금선
    hair_h = min(block_h * 0.92, sym_h * 1.05)
    fade = [0, .55, .85, 1, .85, .55, 0]
    steps = "".join(f'<stop offset="{t}" stop-color="{th["accent"]}" stop-opacity="{f * 0.9:.3f}"/>'
                    for t, f in zip([0, .1, .3, .5, .7, .9, 1], fade))
    defs += f'<linearGradient id="hairline" gradientUnits="userSpaceOnUse" x1="0" y1="{cy - hair_h / 2:.1f}" x2="0" y2="{cy + hair_h / 2:.1f}">{steps}</linearGradient>'
    body.append(f'<g id="hairline"><rect x="{x:.1f}" y="{cy - hair_h / 2:.1f}" width="{hair_w:.1f}" height="{hair_h:.1f}" fill="url(#hairline)"/></g>')
    x += hair_w + gap

    y = cy - block_h / 2
    group = []
    for i, ln in enumerate(title.lines):
        group.append(svg_text(ln, x, y + i * title.step + title.asc, title, th["ink"], "church-name" if i == 0 else None))
    y += title.h + gap_title_rule
    group.append(f'<rect id="under-line" x="{x:.1f}" y="{y:.1f}" width="{rule_w:.1f}" height="{rule_h:.1f}" fill="{th["accent"]}"/>')
    y += rule_h + gap_rule
    if tag:
        for i, ln in enumerate(tag.lines):
            group.append(svg_text(ln, x, y + i * tag.step + tag.asc, tag, th["sub"], "tagline" if i == 0 else None))
        y += tag.h
        if sub:
            y += gap_tag_sub
    if sub:
        for i, ln in enumerate(sub.lines):
            group.append(svg_text(ln, x, y + i * sub.step + sub.asc, sub, th["accentText"], "subtag" if i == 0 else None))
    body.append('<g id="text">' + "".join(group) + '</g>')

    return svg_doc(W, H, "새비젼교회 유튜브 채널 배너 2560×1440", defs, "\n  ".join(body))


# ---------------------------------------------------------------------------
# 2) 썸네일 1280×720
# ---------------------------------------------------------------------------
def build_thumb(title="은혜의 빛 가운데 걸어가라", passage="요한복음 8장 12절",
                date="2026. 12. 13 주일예배", kicker="주일설교", speaker="",
                church="새비젼교회", theme="navy"):
    W, H = 1280, 720
    th = THEMES["thumb"][theme]
    defs = background_defs(W, H, th)
    body = [f'<g id="background">{background_body(W, H, th)}</g>']

    # 워터마크
    ghost_h = 470
    ghost_w = ghost_h * LOGO_AR
    uri_ghost = logo_data_uri(th["ghost"])
    body.append(f'<g id="watermark" opacity="{th["ghostA"]}"><image x="{1006 - ghost_w / 2:.1f}" y="{330 - ghost_h / 2:.1f}" '
                f'width="{ghost_w:.1f}" height="{ghost_h:.1f}" href="{uri_ghost}"/></g>')

    # 테두리
    body.append(f'<g id="frame"><rect x="36" y="36" width="{W - 72}" height="{H - 72}" fill="none" '
                f'stroke="{th["border"]}" stroke-opacity="{th["borderA"]}" stroke-width="2"/></g>')

    x0 = 72
    small_h = 64
    small_w = small_h * LOGO_AR
    uri_logo = logo_data_uri(th["logo"])
    body.append(f'<g id="logo"><image x="{x0}" y="56" width="{small_w:.1f}" height="{small_h:.1f}" '
                f'href="{uri_logo}"/></g>')

    head = block(church, 520, 30, "Medium", 5, 1.2)
    hy = 56 + (small_h - (head.asc + head.desc)) / 2 + head.asc
    group = [svg_text(church, x0 + small_w + 16, hy, head, th["ink"], "church-name")]

    kick = block(kicker, 720, 30, "Medium", 12, 1.2) if kicker.strip() else None
    y = 208
    if kick:
        group.append(f'<rect x="{x0}" y="{y + kick.h / 2 - 1.25:.1f}" width="46" height="2.5" fill="{th["accent"]}" fill-opacity="0.9"/>')
        group.append(svg_text(kicker, x0 + 66, y + kick.asc, kick, th["accentText"], "kicker"))
        y = y + kick.h + 38
    title_top = max(y, 246)

    date_text = date + ("  ·  " + speaker if speaker.strip() else "")
    dblk = block(date_text, 900, 28, "Regular", 2, 1.2) if date_text.strip() else None
    date_bottom = H - 72
    date_top = date_bottom - (dblk.h if dblk else 0)

    # 제목 자동 크기
    best = None
    for size in (92, 86, 80, 74, 68, 62, 56):
        tblk = block(title, 820, size, "Bold", -2, 1.16)
        pblk = block(passage, 900, 40, "Medium", 2, 1.2) if passage.strip() else None
        bottom = title_top + tblk.h + 30 + 3 + (24 + pblk.h if pblk else 0)
        best = (tblk, pblk, bottom)
        if bottom <= date_top - 26 and len(tblk.lines) <= 3:
            break

    tblk, pblk, _ = best
    ty = title_top
    for i, ln in enumerate(tblk.lines):
        group.append(svg_text(ln, x0, ty + i * tblk.step + tblk.asc, tblk, th["ink"], "sermon-title" if i == 0 else None))
    ty += tblk.h + 30
    group.append(f'<rect x="{x0}" y="{ty:.1f}" width="92" height="3" fill="{th["accent"]}" fill-opacity="0.95"/>')
    ty += 3 + 24
    if pblk:
        group.append(svg_text(passage, x0, ty + pblk.asc, pblk, th["accentText"], "passage"))
    if dblk:
        group.append(svg_text(date_text, x0, date_bottom - dblk.desc, dblk, th["sub"], "date"))

    body.append('<g id="text">' + "".join(group) + '</g>')
    return svg_doc(W, H, "새비젼교회 설교 썸네일 1280×720", defs, "\n  ".join(body))


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="새비젼교회 유튜브 배너·썸네일 SVG 생성")
    ap.add_argument("--only", choices=["banner", "thumb", "both"], default="both")
    ap.add_argument("--church", default="새비젼교회")
    ap.add_argument("--tagline", default="말씀과 은혜가 흐르는 공동체")
    ap.add_argument("--subtag", default="주일예배 온라인 중계 · 오전 11시")
    ap.add_argument("--title", default="은혜의 빛 가운데 걸어가라")
    ap.add_argument("--passage", default="요한복음 8장 12절")
    ap.add_argument("--date", default="2026. 12. 13 주일예배")
    ap.add_argument("--kicker", default="주일설교")
    ap.add_argument("--speaker", default="")
    ap.add_argument("--theme", default=None, help="배너 cream|navy|white, 썸네일 navy|cream|emerald")
    ap.add_argument("--out", default=None, help="한 장만 만들 때 저장 경로")
    args = ap.parse_args()

    if args.only in ("banner", "both"):
        out = Path(args.out) if args.out else HERE / "banner_2560x1440.svg"
        svg = build_banner(args.church, args.tagline, args.subtag, args.theme or "cream")
        out.write_text(svg, encoding="utf-8")
        print(f"[배너] {out}  ({len(svg.encode('utf-8')):,} bytes)")
    if args.only in ("thumb", "both"):
        out = Path(args.out) if args.out else HERE / "thumbnail_1280x720.svg"
        svg = build_thumb(args.title, args.passage, args.date, args.kicker, args.speaker,
                          args.church, args.theme or "navy")
        out.write_text(svg, encoding="utf-8")
        print(f"[썸네일] {out}  ({len(svg.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
