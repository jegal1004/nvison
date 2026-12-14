# 새비젼교회 로고 (Saebijeon Church Logo)

1안으로 확정된 새비젼교회 로고를 **이미지 파일**과 **벡터 코드(SVG)** 두 형태로 함께 보관하는 저장소입니다.
웹·주보·현수막·앱 아이콘 어디에 쓰더라도 같은 모양이 나오도록, 한글 「새비젼교회」까지 글자가 아닌 도형(패스)으로 들어 있습니다.

![새비젼교회 로고](images/새비젼교회_로고_투명.png)

## 폴더 구성

```
nvison/
├── images/                      # 이미지 파일 (PNG)
│   ├── 새비젼교회_로고_원본.png     # 1안 원본, 흰 배경, 1254×1254
│   ├── 새비젼교회_로고_투명.png     # 배경 투명, 1254×1254
│   ├── 새비젼교회_심볼_투명.png     # 십자가+비둘기만 자른 정사각형, 투명, 720×720
│   └── 새비젼교회_파비콘_512.png    # 심볼 512×512 (파비콘·앱 아이콘용)
├── code/                        # 코드·벡터
│   ├── logo.svg                 # 전체 로고 벡터 (viewBox 0 0 1254 1254)
│   ├── logo-white.svg           # 어두운 배경용 (십자가·글자 흰색, 빛살은 골드)
│   ├── logo.html                # 브라우저 미리보기 + 복사해 쓰는 사용 예시
│   └── logo.css                 # 크기·반응형·다크 모드·인쇄 스타일
├── youtube/                     # 유튜브 채널 배너·설교 썸네일
│   ├── editor.html              # 문구를 고쳐 PNG로 저장하는 편집기 (단일 파일)
│   ├── banner_2560x1440.svg      # 채널 배너 수정용 SVG
│   ├── thumbnail_1280x720.svg    # 설교 썸네일 수정용 SVG
│   ├── 배너_2560x1440.png         # 기본 배너 PNG
│   ├── 설교_썸네일_1280x720.png    # 기본 썸네일 PNG
│   ├── 채널_소개_및_운영_매뉴얼.md  # 채널 소개글·핸들·재생목록·주간 체크리스트
│   ├── make_svg.py / make_assets.py / build_editor.py   # 재생성 스크립트
│   ├── screenshots/             # 편집기 화면 캐프처
│   └── README.md                # 사용법·규격·검증 기록
└── README.md
```

## 컬러

| 이름 | 코드 | 쓰임 |
|---|---|---|
| 네이비 Navy | `#0B2D5C` | 십자가, 비둘기, 「새비젼교회」 글자 |
| 골드 Gold | `#F1B25A` | 빛살 바깥쪽 |
| 크림 Cream | `#FDF5EA` | 빛살 안쪽(중심부) |
| 화이트 White | `#FFFFFF` | 배경, 다크 배경용 로고의 글자 |

빛살은 **크림 → 골드**로 번지는 그라데이션입니다. 갈래마다 안쪽이 옅고 바깥끝이 진하도록 `logo.svg` 안에 갈래별 선형 그라데이션(`sbjRay1`~`sbjRay11`)으로 들어 있습니다.

## 사용 방법

### 1) 웹 — 이미지로 넣기 (가장 간단)

```html
<img src="code/logo.svg" alt="새비젼교회" style="width:200px;height:auto">
```

### 2) 웹 — 다크 모드 자동 전환

```html
<picture>
  <source srcset="code/logo-white.svg" media="(prefers-color-scheme: dark)">
  <img src="code/logo.svg" alt="새비젼교회" width="200" height="200">
</picture>
```

### 3) 웹 — 스타일시트 클래스

```html
<link rel="stylesheet" href="code/logo.css">
<img class="sbj-logo sbj-logo--md" src="code/logo.svg" alt="새비젼교회">
```

| 클래스 | 결과 폭 |
|---|---|
| `.sbj-logo--xs` | 40px |
| `.sbj-logo--sm` | 80px |
| `.sbj-logo--md` | 160px |
| `.sbj-logo--lg` | 320px |
| `.sbj-logo--responsive` | 화면 폭에 따라 96~320px |
| `.sbj-header`, `.sbj-header__logo` | 주보·웹 헤더용 |

### 4) HTML 안에 직접 붙여넣기

`code/logo.svg`를 열어 `<svg …>`부터 `</svg>`까지 통째로 복사해 넣으면 됩니다.
파일을 따로 올릴 수 없는 주보 템플릿·뉴스레터에 유용합니다.
같은 페이지에 두 번 이상 넣을 때는 그라데이션 `id`(`sbjRay1`~`sbjRay11`)가 겹치므로 `<img>` 방식을 권합니다. `logo.svg`와 `logo-white.svg`도 같은 `id`를 쓰므로 한 페이지에 동시에 인라인으로 넣지 마세요.

### 5) 파비콘 · 앱 아이콘

```html
<link rel="icon" href="images/새비젼교회_파비콘_512.png" sizes="512x512" type="image/png">
<link rel="apple-touch-icon" href="images/새비젼교회_파비콘_512.png">
```

### 6) 주보 · 한글 문서 · 인쇄

- 이미지: `images/새비젼교회_로고_투명.png` (배경 투명, 1254×1254)
- 벡터: `code/logo.svg` — 한글 「새비젼교회」가 도형이라 폰트가 없는 컴퓨터·인쇄소에서도 똑같이 보입니다.

## 유튜브 채널 이미지·운영 자료 (`youtube/`)

채널 아트(배너)와 설교 썸네일을 **브라우저에서 문구만 바꿔 바로 PNG로 저장**하는 편집기와, Figma·Canva·일러스트레이터에서 고칠 수 있는 SVG 원본입니다.

| 파일 | 내용 |
|---|---|
| `youtube/editor.html` | **이미지 편집기** — 채널 배너(2560×1440) / 설교 썸네일(1280×720) 탭, 테마 4종, 안전 영역 가이드, PNG · JPG 저장. 로고가 내장된 단일 파일이라 인터넷 없이 열립니다 |
| `youtube/banner_2560x1440.svg` | 채널 배너 수정용 SVG (글자·색·위치 편집 가능) |
| `youtube/thumbnail_1280x720.svg` | 설교 썸네일 수정용 SVG |
| `youtube/배너_2560x1440.png` · `설교_썸네일_1280x720.png` | 편집기 기본값으로 뽑은 완성본 |
| `youtube/채널_소개_및_운영_매뉴얼.md` | 채널 소개글(복사·붙여넣기용), 추천 핸들·키워드, 재생목록 4분할, 주간 업로드·실시간 예배 체크리스트 |
| `youtube/README.md` | 사용법·디자인 규칙·재생성 방법·자동 검증 44항목 결과 |

**쓰는 법** — `youtube/editor.html`을 내려받아 브라우저로 열고, 문구를 고친 뒤 `PNG 다운로드`를 누르면 화면 크기와 상관없이 원본 해상도로 저장됩니다. 배너는 휴대폰에서 가운데 1546×423만 보이므로 안내선 안에 내용을 두었습니다. 썸네일은 오른쪽 아래 재생시간 배지 자리를 비워 두었습니다.

![편집기 화면](youtube/screenshots/editor-banner.png)

## 미리보기

`code/logo.html`을 브라우저로 열면 라이트/다크 배경, 크기별, 주보 헤더 예시와 복사용 코드를 한 번에 볼 수 있습니다.
(같은 폴더의 `logo.svg`, `logo-white.svg`, `logo.css`를 참조합니다.)

## 제작·검증 메모

- 원본 PNG(1254×1254)를 3개 레이어(빛살 / 십자가+비둘기 / 글자)로 나눠 벡터 추적하고, 빛살은 갈래별 그라데이션으로 재구성했습니다.
- 원본과의 픽셀 비교: 평균 색차 **0.66/255**, 어두운 마크(십자가·비둘기·글자) 형태 일치도 **97.9%**, 빛살 경계 오차 1px 이내.
- SVG는 `viewBox="0 0 1254 1254"` 기준이며 `rays` / `mark` / `wordmark` 그룹으로 나뉘어 있어 필요하면 그룹 단위로 고칠 수 있습니다.
