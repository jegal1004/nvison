#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
editor.html 빌드 스크립트
=========================

`editor.template.html` 의 `__LOGO_B64__` 자리에 로고 심볼 PNG(`assets/logo_symbol.png`)를
base64 data URI 로 끼워 넣어, 외부 파일 없이 혼자 동작하는 `editor.html` 을 만듭니다.

    python3 work/church-youtube/build_editor.py

로고를 바꾸려면 `assets/logo_symbol.png` 를 갈아 끼우고 이 스크립트를 다시 실행하면 됩니다.
"""

from __future__ import annotations

import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "editor.template.html"
LOGO = HERE / "assets" / "logo_symbol.png"
OUT = HERE / "editor.html"


def main() -> None:
    b64 = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    uri = "data:image/png;base64," + b64
    html = TEMPLATE.read_text(encoding="utf-8")
    if "__LOGO_B64__" not in html:
        raise SystemExit("템플릿에 __LOGO_B64__ 자리가 없습니다.")
    html = html.replace("__LOGO_B64__", uri)
    OUT.write_text(html, encoding="utf-8")
    print(f"빌드 완료: {OUT}  ({len(html.encode('utf-8')):,} bytes, 로고 {len(uri):,} bytes)")


if __name__ == "__main__":
    main()
