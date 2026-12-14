#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""새비젼교회 유튜브 이미지 에디터 — 렌더링·동작 자동 검증 + 스크린샷·PNG 산출물 생성

실행
  PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers \
  LD_LIBRARY_PATH=/workspace/.christlibs/usr/lib/x86_64-linux-gnu:/workspace/.christlibs/lib/x86_64-linux-gnu \
  python3 work/church-youtube/verify_editor.py

검증 항목
  1) 콘솔·런타임 에러 0, 실패 요청 0, 외부(CDN) 요청 0
  2) 390px·1280px 가로 스크롤 0
  3) 문구 수정·테마 전환·가이드 토글이 미리보기에 즉시 반영
  4) PNG 다운로드 실제 해상도(2560×1440 / 1280×720)와 파일명, 썸네일 파일 용량(2MB 이하)
  5) 줄바꿈·긴 제목 자동 축소, 되돌리기, 새로고침 후 문구 유지(localStorage)
  6) SVG 원본 2종 구조(XML·viewBox·text 요소)와 Chromium 렌더링
  7) 스크린샷: screenshots/*.png, 산출물: 배너_2560x1440.png · 설교_썸네일_1280x720.png

이 작업 환경에는 한글 시스템 글꼴이 없어, 화면 캡처·PNG 산출물은 저장소와 같은
Noto Sans KR(workfonts/NotoSansKR-VF.ttf)을 테스트 페이지에 @font-face 로 주입해 만듭니다.
(사용자의 휴대폰·PC 브라우저는 기기에 있는 한글 글꼴을 그대로 씁니다.)
"""

from __future__ import annotations

import functools
import http.server
import os
import socketserver
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SHOTS = HERE / "screenshots"
FONT = ROOT / "workfonts" / "NotoSansKR-VF.ttf"

results: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("  OK   " if ok else "  FAIL ") + name + ((" — " + str(detail)) if detail else ""))
    return ok


FONT_FACE = """
@font-face{
  font-family:'Noto Sans KR';
  src:url('/workfonts/NotoSansKR-VF.ttf') format('truetype-variations');
  font-weight:100 900; font-style:normal; font-display:block;
}
"""

HASH_JS = """(id) => {
  const c = document.getElementById(id);
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let h = 2166136261;
  for (let i = 0; i < d.length; i += 997) { h ^= d[i]; h = Math.imul(h, 16777619); }
  return h >>> 0;
}"""


def serve(directory: Path):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    httpd.RequestHandlerClass.log_message = lambda *a, **k: None
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, httpd.server_address[1]


def hide_toast(page):
    page.evaluate("() => {const t = document.getElementById('toast'); if (t) t.classList.remove('on');}")


def png_size(path: Path):
    with Image.open(path) as im:
        return im.size


def main():
    SHOTS.mkdir(exist_ok=True)
    httpd, port = serve(ROOT)

    # 이 환경에는 한글 시스템 글꼴이 없어, editor.html 사본에 @font-face 를 <head> 에 넣어
    # 폰트가 처음부터 있는 상태로 검증합니다. (배포 파일 editor.html 은 건드리지 않습니다.)
    src = (HERE / "editor.html").read_text(encoding="utf-8")
    page_copy = HERE / "_verify_editor.html"
    page_copy.write_text(src.replace("<head>", "<head><style>" + FONT_FACE + "</style>", 1), encoding="utf-8")
    base = f"http://127.0.0.1:{port}/work/church-youtube/_verify_editor.html"

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ================= 데스크톱 =================
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                                  locale="ko-KR", accept_downloads=True)
        page = ctx.new_page()
        console_errors, page_errors, requests = [], [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.goto(base, wait_until="load")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(500)
        page.evaluate("window.__editor.render()")

        check("페이지 제목", "새비젼교회" in page.title() and "유튜브" in page.title(), page.title())
        check("한글 글꼴 적용(검증용 Noto Sans KR 주입)", page.evaluate("document.fonts.check('700 132px \"Noto Sans KR\"')"))
        check("외부(CDN) 요청 없음", all(u.startswith(f"http://127.0.0.1:{port}") or u.startswith("data:") for u in requests),
              f"{len(requests)}건 모두 로컬/내장")

        # --- 가로 스크롤 ---
        for w in (390, 1280):
            page.set_viewport_size({"width": w, "height": 800})
            page.wait_for_timeout(350)
            sw = page.evaluate("document.documentElement.scrollWidth")
            check(f"{w}px 가로 스크롤 없음", sw <= w, f"scrollWidth={sw}")
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(350)

        # --- 배너 기본 상태 ---
        canvas_info = page.evaluate("() => {const c = document.getElementById('cv-banner');"
                                    " return [c.width, c.height, Math.round(c.getBoundingClientRect().width)];}")
        check("배너 캔버스 미리보기 표시", canvas_info[0] > 800 and canvas_info[1] > 400 and canvas_info[2] > 400,
              f"backing {canvas_info[0]}×{canvas_info[1]}, 표시 폭 {canvas_info[2]}px")

        h0 = page.evaluate(HASH_JS, "cv-banner")
        page.fill("#b-church", "부산새비젼교회")
        page.wait_for_timeout(300)
        h1 = page.evaluate(HASH_JS, "cv-banner")
        check("교회명 수정 → 미리보기 반영", h0 != h1, f"{h0} → {h1}")

        page.fill("#b-tagline", "말씀으로 세워지는 공동체")
        page.wait_for_timeout(250)
        h2 = page.evaluate(HASH_JS, "cv-banner")
        check("부제 1 수정 → 미리보기 반영", h1 != h2)

        page.fill("#b-subtag", "주일예배 온라인 중계 · 오전 9시 / 11시")
        page.wait_for_timeout(250)
        h3 = page.evaluate(HASH_JS, "cv-banner")
        check("부제 2 수정 → 미리보기 반영", h2 != h3)

        # --- 테마 ---
        theme_hashes = {}
        for key in ("cream", "navy", "white"):
            page.click(f'.theme[data-group="banner"][data-theme="{key}"]')
            page.wait_for_timeout(250)
            theme_hashes[key] = page.evaluate(HASH_JS, "cv-banner")
        check("배너 테마 3종 모두 다른 결과", len(set(theme_hashes.values())) == 3, theme_hashes)
        check("테마 선택 표시(aria-checked)", page.get_attribute('.theme[data-group="banner"][data-theme="white"]', "aria-checked") == "true")

        # --- 가이드 토글 ---
        vis_on = page.evaluate("getComputedStyle(document.querySelector('#gd-banner .rect-safe')).display")
        page.uncheck("#b-guide")
        page.wait_for_timeout(150)
        vis_off = page.evaluate("getComputedStyle(document.getElementById('gd-banner')).display")
        page.check("#b-guide")
        page.wait_for_timeout(150)
        vis_back = page.evaluate("getComputedStyle(document.getElementById('gd-banner')).display")
        check("모바일 안전 영역 가이드 ON/OFF", vis_on != "none" and vis_off == "none" and vis_back != "none",
              f"{vis_on} / {vis_off} / {vis_back}")
        ratio = page.evaluate("() => {const r = document.querySelector('#gd-banner .rect-safe').getBoundingClientRect();"
                              "const c = document.getElementById('cv-banner').getBoundingClientRect();"
                              "return [r.width / c.width, r.height / c.height];}")
        check("가이드 비율 = 1546/2560 · 423/1440",
              abs(ratio[0] - 1546 / 2560) < 0.002 and abs(ratio[1] - 423 / 1440) < 0.002,
              f"{ratio[0]:.4f} / {ratio[1]:.4f}")

        # --- 되돌리기 ---
        page.click('[data-reset="banner"]')
        page.wait_for_timeout(250)
        check("배너 처음 문구로 되돌리기",
              page.input_value("#b-church") == "새비젼교회" and page.input_value("#b-subtag").startswith("주일예배 온라인 중계"),
              page.input_value("#b-church"))
        page.click('.theme[data-group="banner"][data-theme="cream"]')
        page.wait_for_timeout(200)

        # --- 배너 다운로드 ---
        out_banner = HERE / "배너_2560x1440.png"
        with page.expect_download() as dl:
            page.click('[data-dl="banner"][data-type="png"]')
        d = dl.value
        d.save_as(out_banner)
        size = png_size(out_banner)
        check("배너 PNG 다운로드 = 2560×1440", size == (2560, 1440), f"{size[0]}×{size[1]}, {out_banner.stat().st_size / 1048576:.2f}MB")
        check("배너 파일명", d.suggested_filename == "새비젼교회_유튜브_배너_2560x1440.png", d.suggested_filename)
        check("배너 용량 6MB 이하(YouTube 한도)", out_banner.stat().st_size < 6 * 1048576)

        hide_toast(page)
        page.wait_for_timeout(250)
        page.screenshot(path=str(SHOTS / "editor-banner.png"), full_page=True)

        # 테마별 배너 캡처
        page.click('.theme[data-group="banner"][data-theme="navy"]')
        page.uncheck("#b-guide")
        page.wait_for_timeout(300)
        page.locator("#cv-banner").screenshot(path=str(SHOTS / "banner-theme-navy.png"))
        page.click('.theme[data-group="banner"][data-theme="cream"]')
        page.check("#b-guide")
        page.wait_for_timeout(200)

        # ================= 썸네일 =================
        page.click("#tab-thumb")
        page.wait_for_timeout(350)
        check("설교 썸네일 탭 전환", page.is_visible("#panel-thumb") and page.is_visible("#stage-thumb"))

        t0 = page.evaluate(HASH_JS, "cv-thumb")
        page.click('#kicker-chips button[data-kicker="수요예배"]')
        page.wait_for_timeout(250)
        check("상단 라벨 빠른 선택(수요예배)",
              page.input_value("#t-kicker") == "수요예배" and page.evaluate(HASH_JS, "cv-thumb") != t0)

        page.fill("#t-title", "물 위를 걸으신 예수님을 바라보며\n두려움을 넘어서는 믿음")
        page.wait_for_timeout(300)
        two_line = page.evaluate(HASH_JS, "cv-thumb")
        page.fill("#t-title", "물 위를 걸으신 예수님을 바라보며 두려움을 넘어서는 믿음과 소망의 길")
        page.wait_for_timeout(300)
        one_para = page.evaluate(HASH_JS, "cv-thumb")
        check("제목 엔터 줄바꿈 · 자동 줄바꿈 모두 렌더링", two_line != one_para, f"{two_line} / {one_para}")

        page.fill("#t-passage", "마태복음 14장 22~33절")
        page.fill("#t-date", "2026. 12. 20 주일예배")
        page.fill("#t-speaker", "김은섭 목사")
        page.wait_for_timeout(300)
        check("본문·날짜·설교자 입력 반영", page.evaluate(HASH_JS, "cv-thumb") != one_para)

        # 테마 3종
        th = {}
        for key in ("navy", "cream", "emerald"):
            page.click(f'.theme[data-group="thumb"][data-theme="{key}"]')
            page.wait_for_timeout(250)
            th[key] = page.evaluate(HASH_JS, "cv-thumb")
            if key != "navy":
                page.uncheck("#t-guide")
                page.wait_for_timeout(150)
                page.locator("#cv-thumb").screenshot(path=str(SHOTS / f"thumb-theme-{key}.png"))
                page.check("#t-guide")
                page.wait_for_timeout(150)
        check("썸네일 테마 3종 모두 다른 결과", len(set(th.values())) == 3, th)
        page.click('.theme[data-group="thumb"][data-theme="navy"]')
        page.wait_for_timeout(200)

        # 재생시간 가이드
        page.uncheck("#t-guide")
        page.wait_for_timeout(120)
        badge_off = page.evaluate("getComputedStyle(document.getElementById('gd-thumb')).display")
        page.check("#t-guide")
        page.wait_for_timeout(120)
        badge_on = page.evaluate("getComputedStyle(document.getElementById('gd-thumb')).display")
        check("재생시간 영역 가이드 ON/OFF", badge_off == "none" and badge_on != "none")
        br = page.evaluate("() => {const r = document.querySelector('#gd-thumb .rect-badge').getBoundingClientRect();"
                           "const c = document.getElementById('cv-thumb').getBoundingClientRect();"
                           "return [r.width / c.width, r.height / c.height, (c.right - r.right) / c.width, (c.bottom - r.bottom) / c.height];}")
        check("배지 가이드 위치(우측·하단 24px)", abs(br[2] - 24 / 1280) < 0.002 and abs(br[3] - 24 / 720) < 0.002,
              f"가로 {br[0]:.3f}, 세로 {br[1]:.3f}, 여백 {br[2]:.4f}/{br[3]:.4f}")

        # 되돌리기 + 다시 기본값으로
        page.click('[data-reset="thumb"]')
        page.wait_for_timeout(250)
        check("썸네일 처음 문구로 되돌리기",
              page.input_value("#t-kicker") == "주일설교" and page.input_value("#t-speaker") == "")

        # 썸네일 다운로드
        out_thumb = HERE / "설교_썸네일_1280x720.png"
        with page.expect_download() as dl2:
            page.click('[data-dl="thumb"][data-type="png"]')
        d2 = dl2.value
        d2.save_as(out_thumb)
        size2 = png_size(out_thumb)
        check("썸네일 PNG 다운로드 = 1280×720", size2 == (1280, 720), f"{size2[0]}×{size2[1]}, {out_thumb.stat().st_size / 1048576:.2f}MB")
        check("썸네일 파일명(날짜 포함)", "새비젼교회_설교_썸네일_2026-12-13_1280x720.png" == d2.suggested_filename, d2.suggested_filename)
        check("썸네일 용량 2MB 이하(YouTube 한도)", out_thumb.stat().st_size <= 2 * 1048576,
              f"{out_thumb.stat().st_size / 1048576:.2f}MB")

        hide_toast(page)
        page.wait_for_timeout(250)
        page.screenshot(path=str(SHOTS / "editor-thumb.png"), full_page=True)

        # JPG 저장(용량 작게)
        with page.expect_download() as dl3:
            page.click('[data-dl="thumb"][data-type="jpg"]')
        jpg = HERE / "screenshots" / "_thumb-check.jpg"
        dl3.value.save_as(jpg)
        check("JPG 저장 동작", png_size(jpg) == (1280, 720) and jpg.stat().st_size < out_thumb.stat().st_size,
              f"{jpg.stat().st_size / 1024:.0f}KB")
        jpg.unlink()

        # --- 새로고침 후 문구 유지 ---
        page.fill("#t-title", "새로고침 뒤에도 남는 제목")
        page.wait_for_timeout(350)
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check("새로고침 후 문구 유지(localStorage)", page.input_value("#t-title") == "새로고침 뒤에도 남는 제목",
              page.input_value("#t-title"))
        page.evaluate("window.__editor && (window.__editor.state.thumb.title = '은혜의 빛 가운데 걸어가라')")
        page.click("#tab-thumb")
        page.click('[data-reset="thumb"]')
        page.wait_for_timeout(250)

        check("콘솔 에러 0 (데스크톱)", len(console_errors) == 0, console_errors[:3])
        check("런타임 에러 0 (데스크톱)", len(page_errors) == 0, page_errors[:3])
        ctx.close()

        # ================= 모바일 =================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR", accept_downloads=True)
        mp = mctx.new_page()
        m_console, m_page = [], []
        mp.on("console", lambda m: m_console.append(m.text) if m.type == "error" else None)
        mp.on("pageerror", lambda e: m_page.append(str(e)))
        mp.goto(base, wait_until="load")
        mp.evaluate("document.fonts.ready")
        mp.wait_for_timeout(500)
        mp.evaluate("window.__editor.render()")
        mp.wait_for_timeout(200)

        check("모바일 390px 가로 스크롤 없음", mp.evaluate("document.documentElement.scrollWidth") <= 390,
              mp.evaluate("document.documentElement.scrollWidth"))
        check("모바일 하단 저장 바 표시", mp.is_visible(".mobile-bar"))
        bar_label = mp.inner_text("#m-dl")
        check("모바일 저장 버튼 문구(배너)", "2560×1440" in bar_label, bar_label)
        hide_toast(mp)
        mp.wait_for_timeout(200)
        mp.screenshot(path=str(SHOTS / "mobile-banner.png"))
        mp.evaluate("() => {document.querySelector('.mobile-bar').style.visibility = 'hidden';}")
        mp.screenshot(path=str(SHOTS / "mobile-banner-full.png"), full_page=True)
        mp.evaluate("() => {document.querySelector('.mobile-bar').style.visibility = '';}")

        with mp.expect_download() as mdl:
            mp.click("#m-dl")
        msize = Path(mdl.value.path()).stat().st_size
        check("모바일 PNG 저장(배너 2560×1440)", png_size(Path(mdl.value.path())) == (2560, 1440),
              f"{msize / 1048576:.2f}MB")

        mp.click("#tab-thumb")
        mp.wait_for_timeout(350)
        check("모바일 저장 버튼 문구(썸네일)", "1280×720" in mp.inner_text("#m-dl"), mp.inner_text("#m-dl"))
        hide_toast(mp)
        mp.wait_for_timeout(200)
        mp.screenshot(path=str(SHOTS / "mobile-thumb.png"))
        mp.evaluate("() => {document.querySelector('.mobile-bar').style.visibility = 'hidden';}")
        mp.screenshot(path=str(SHOTS / "mobile-thumb-full.png"), full_page=True)
        mp.evaluate("() => {document.querySelector('.mobile-bar').style.visibility = '';}")

        check("콘솔 에러 0 (모바일)", len(m_console) == 0, m_console[:3])
        check("런타임 에러 0 (모바일)", len(m_page) == 0, m_page[:3])
        mctx.close()

        # ================= file:// 로 열기 =================
        fctx = browser.new_context(viewport={"width": 1280, "height": 800})
        fp = fctx.new_page()
        f_err = []
        fp.on("pageerror", lambda e: f_err.append(str(e)))
        fp.on("console", lambda m: f_err.append(m.text) if m.type == "error" else None)
        fp.goto((HERE / "editor.html").as_uri(), wait_until="load")
        fp.wait_for_timeout(700)
        check("file:// 로 직접 열어도 동작", fp.evaluate("document.getElementById('cv-banner').width") > 100 and not f_err,
              f_err[:2])
        fctx.close()

        # ================= SVG 검증·렌더 =================
        for name, w, h in (("banner_2560x1440.svg", 2560, 1440), ("thumbnail_1280x720.svg", 1280, 720)):
            path = HERE / name
            ok = path.exists()
            if not ok:
                check(f"SVG 존재 {name}", False)
                continue
            root = ET.parse(path).getroot()
            texts = root.iter("{http://www.w3.org/2000/svg}text")
            n_text = sum(1 for _ in texts)
            n_img = sum(1 for _ in root.iter("{http://www.w3.org/2000/svg}image"))
            check(f"SVG 구조 {name}", root.get("width") == str(w) and root.get("height") == str(h) and n_text >= 3 and n_img >= 1,
                  f"viewBox={root.get('viewBox')}, text {n_text}개, image {n_img}개, {path.stat().st_size / 1024:.0f}KB")

            # 글꼴을 넣은 사본으로 렌더링해 확인
            svg = path.read_text(encoding="utf-8")
            svg = svg.replace("<defs>", "<defs><style>" + FONT_FACE + "</style>", 1)
            tmp = HERE / f"_render_{name}"
            tmp.write_text(svg, encoding="utf-8")
            rctx = browser.new_context(viewport={"width": w, "height": h})
            rp = rctx.new_page()
            rp.goto(f"http://127.0.0.1:{port}/work/church-youtube/{tmp.name}", wait_until="load")
            rp.wait_for_timeout(700)
            shot = SHOTS / ("svg-banner-render.png" if name.startswith("banner") else "svg-thumb-render.png")
            rp.screenshot(path=str(shot))
            check(f"SVG 렌더링 {name}", shot.stat().st_size > 20000, shot.name)
            rctx.close()
            tmp.unlink()

        browser.close()

    httpd.shutdown()
    (HERE / "_verify_editor.html").unlink(missing_ok=True)

    ok = sum(1 for _, good, _ in results if good)
    print(f"\n=== {ok}/{len(results)} 통과 ===")
    if ok != len(results):
        for name, good, detail in results:
            if not good:
                print("실패 •", name, detail)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
