# 글로벌비전교회 홈페이지 시안 — 아름다운은혜교회 스타일 (gvch-home-bg)

- 라이브: https://aichurchsystem.github.io/gvch-home-bg/
- 배포 소스: `work/_pages-aichurchsystem/gvch-home-bg/`
- 2026-12-26 밤(v3) — 주보 펼침면·영상·웹툰·교회 소개 탭 개편 (커밋 `0418d8`)
- 2026-12-26 17시(v4) — **12-27 주보(제49주) 반영 → 556회** · **UUPG 중보 전체 548편 이전**(`uupg-data.js`, 목록·검색·상세) — 배포 전
- 2026-12-26 밤(v5) — **배포 전(로컬만)** · 모자이크 15타일 전부 영상(유아세례 `hero-baptism.mp4`·단체사진 `20-church-group-2024.jpg` 포함) · 히어로 맨 꼭대기 꽉 채움(로고 삭제·상단 반투명 알약) · **청색 메뉴 띠**(`#hdnav`, 히어로 바로 아래) · BTL 카드=일독 배지(`card-btl-badge.jpg`) · UUPG 카드=종족 사진 콜라주(`card-uupg-mosaic.jpg`) · AI 목회 도구·웨스트민스터 한 줄 전체 카드 · snsban QR 5장 각각 링크+오렌지 호버 · 검증 `build/check_v5.py` · **v5b** 단체사진 ↔ 찬양 클립 자리 맞바꿈 — hm-r1 맨 위 큰 타일=단체사진 `kb-r1-church-group.mp4`·`20-church-group-2024.jpg`(720×478, 원본 전체 폭 유지·위아래 블러 배경), hm-r3 맨 아래 작은 타일=찬양 `clip-r3-praise.mp4`(470×230, main-video 24.6~29.9s) · 생성 `build/make_r1swap.py` · 검증 `build/check_v5_v3.py`
- 2026-12-26 밤(v6) — **주메뉴 「선교 소식」**(`uupg.html`) 추가 · `uupg.html` = **두 탭**(「UUPG 중보」 그대로 + 「선교 현황」: 한국 중심 세계 지도·동아시아 16곳 점 + 연도별 기록 13차례, 중국·일본·필리핀) · **관리자 페이지 `admin.html`** 신설(마스터키 `Church0515`, 「주보 자료실」·「주일 헌금 내역」 잠금 뒤에만) · 대표전화 자리표 → **02-429-1318** 전면 치환 · `sub.css?v=20261226c` · `admin.css` 신설

## 페이지

| 파일 | 내용 |
|---|---|
| `index.html` | 홈 — 히어로 → **영상**(메인 mp4·BTL 3분·청소년 찬양) → 5카드 → **새벽예배/설교 채널**(유튜브 썸네일·5채널 QR) → **교회 주보 미리보기**(가로 3단 펼침면 → `jubo.html`) → **목사님 저서**(자동 흐르는 슬라이드) → **웹툰 「빛을 삼킨 소년」** → 교회 소식 → 오시는 길(교회 외관) |
| `jubo.html` | **교회 주보 전용 페이지** — **실제 교회 주보 발행본 이미지(앞면·뒷면 펼침면, 2026-03-22~12-20 40주)**을 크게 보여 주고 누르면 원본 크기(1588×832)로 확대하는 라이트박스, 모바일은 앞면·뒷면 탭, **지난 주보 게시판 556회**(2016-04-03~2026-12-27; 발행본 없는 주차는 글씨 재구성 3단 펼침면·3D 책장 넘김) |
| `study.html` | **성경공부 — 하이델베르크 요리문답 주간 문답** (2026-12-31 신설, 머리 메뉴 「교회 주보」 옆) — 한 주 한 문항씩 회차 카드(연도 칩 · 4회차씩 이전/다음 넘김, 최신 먼저), 누르면 질문·답·성구 증거·해설·나눔 질문이 펼쳐짐. 데이터 `study-data.js`(정적 초안) 위에 서버 `studyData`(관리자 「성경공부 문답」 탭에서 저장)를 덧입힘 |
| `about.html` | 교회 소개 — 7탭: 담임목사 소개(공식 사진·5채널 QR) / 중직자 소개 / 교회 소식 / 교회 안내(외관·카드·예배시간) / **교회 연혁**(전체 연혁표 141건·연도 칩 → `history-YYYY.html`) / 학습·세례 명단 / 교역자 부임·사임 |
| `history-YYYY.html` | **교회 연혁 연도별 페이지 (2027-01-02 신설, 1997~2027 22개)** — `about.html` 「교회 연혁」에서 그 해만 나눠 보여 줌(그 해 항목만 · 위 연도 칩 · 이전/다음 해 · 「전체 연혁표 보기」) + **그 해의 사진 자리**(`admin-data/history-photos.js` 가 비어 있으면 「YYYY년에 대한 사진은 아직 없습니다」). 2027년은 「기록 준비 중」 빈 해. **자동 생성** `tools/build_history_pages.py` ← `about.html` (손으로 고치지 않는다) |
| `worship.html` | 예배 안내 — 예배 시간·주일예배 순서 |
| `uupg.html` | **선교 소식** — 두 탭: ① 「UUPG 중보」 이번 주 UUPG 중보(제564번째 본도 포라자)·선포와 기도·**지난 UUPG 중보 전체 548편**(연도 필터·검색·상세 모달, `uupg-data.js`·`assets/uupg/`) ② 「선교 현황」 세계 지도·동아시아 16곳·**연도별 기록 13차례**(2008~2019 중국·일본·필리핀, `uupg.html#status`) |
| `admin.html` | **관리자 페이지**(`noindex`) — 마스터키 `Church0515`(대소문자·공백 무관)로 잠금해제. ① 「주보 자료실」 556회 목록·검색·본문(예배 순서·기도제목·UUPG·요리문답)·발행본 앞뒤 이미지·**새 주보 올리기(추가/수정)** ② 「주일 헌금 내역」 향기로운 예물 주차별 성명·인원수. 잠금 전에는 데이터 스크립트를 불러오지 않음 |
| `btl.html` | BTL — 앱 스크린샷 3장·「박재용 목사가 직접 기획·제작」·앱 열기 |
| `welcome.html` | 새가족 안내 — 3D 디오라마 3장 |
| `toon.html` | 웹툰 「빛을 삼킨 소년」 — 메인 포스터·1~7장 포스터·182화 완결·웹툰 앱/gvmission.org/toon |

## 데이터·생성 스크립트 (`build/`)
- `make_bulletin.py` → `jubo-data.js`(556회), `build/out/jubo-latest-front.html`, `assets/jubo/*`
  - 입력: `work/hub-deploy/jubo-preview/data/*.json`(2026-11-29~12-27, 5주) + `work/webjubo/archive/20*.json`(551회)
  - 주간 JSON 생성: `work/jubo-weekly-build/build_2026-12-27.py` (원문 `seclab_bulletin_board/13626`, 2026.12.26 14:03 게시)
  - `FIX_META`: 최근 5주 호수·주차를 발행본 머리띠 값으로 보정(11-29=제17권 48호 제48주 … 12-20=51호 제51주, 12-27=52호 제52주)
- `make_jubo_images.py` → `assets/jubo/YYYY-MM-DD-앞|뒤.jpg`(1588×832 q86) + `-thumb.jpg` + `jubo-images.js` (`window.JUBO_IMG`)
  - 원본: `work/주보-재제작/발행/2026/주보-YYYYMMDD-앞|뒤.png|jpg` — **그 폴더에 새 회차 파일이 들어오면 이 스크립트만 다시 돌리면** 주보 첫 화면에 바로 붙는다(최신 = 발행본 이미지가 있는 가장 최근 주차)
  - `test_jubo_v4.py`·`check_jubo_widths.py` — 발행본 펼침면·라이트박스·목록·모바일 검증, `preview/v4-*.jpg`
- `uupg_crawl.py` → `uupg_imgs.py` → `make_uupg.py` → `uupg-data.js` (gvch.kr `mission_uupg_board` 548편, 2016-03-26~2026-12-22, 사진 504편)
- `verify_1227.py` → `preview/*` (v4 검증·스크린샷)
  - 개인정보: 성도·교역자 실명→역할, 전화·이메일·헌금 명단 제외
- `make_subpages.py` → about/worship/uupg/btl/welcome/toon.html
- `patch_index_v3.py` → `build/index.v2.html` → `index.html`
- `make_previews_v3.py` → `preview/*.jpg`, `test_jubo.py`·`test_all.py`·`live_check_v3.py` 검증
- **선교 현황**: `make_mission_status.py` → `build/out/world_map_paths.json` (Natural Earth 110m 퍼블릭 도메인 세계 지도 → 인라인 SVG 경로) · `build/data/mission_status.json` (옛 홈페이지 `gvch.kr/mission_status` 표) · `make_uupg_v2.py` → `uupg.html` 두 탭 판 (한 번만 실행) · 검증 `shot_mission.py` → `preview/mission-*.jpg`
- **관리자 자료**: `make_admin_offering.py` → `admin-data/offering-enc.js` (AES-256-GCM 암호문, 키 = 관리자 키)
  - 입력: `work/hub-deploy/jubo-preview/data/*.json` 의 `offering`(주차 W → 직전 주일 W−7일 헌금) + `build/offering-extra.json`(옛 홈페이지 게시판 `gvch.kr/seclab_offering_board`에서 확인해 옮긴 주차)
  - `admin-data/jubo-extra.js` — 손으로 덧붙이는 주보(`window.JUBO_EXTRA = {issues:[], images:{}}`)
  - 검증 `test_admin.py`, 전 페이지 `smoke_all.py` → `preview/admin-*.jpg`

## 사역자 소개 · 동역자 소개 — 사진 카드와 풍경 배경 (2027-01-02)

- `about.html` 탭 이름: `담임목사 소개`→**「사역자 소개」**(`#shepherd`), `중직자 소개`→**「동역자 소개」** (`#officers`). 본문 소제목도 `01 사역자 소개`·`02 동역자 소개`.
- 「동역자 소개」 사진 카드 25장(교역자 23 + 평신도 2) — **세로 3:4(300×400) · 네 모서리 12px 라운드 · 전원 같은 크기**(6열, ≤900px 4열, ≤760px 3열). 사진은 **누끼·배경 합성 없이 원본 배경 그대로** 비율 유지 크롭으로 꽉 채운다. 사진 아래에 붙는 **짙은 남청 띠**에 직분(연녹색)·이름(흰색)을 함께 적는다(`figure.ostaff-card > .ostaff-ph + figcaption.ostaff-cap`).
  - 사진 파일 `assets/officers/2026/<이름>.webp` (300×400, 장당 5~14KB) — 교역자는 서울강동노회 인명부 `work/dongno-photo-20261222/photos.plain.json`(김소영 목사는 동명이인이라 `김소영A`), 평신도는 2026-12-26 첨부 사진. 만드는 스크립트 `tools/build_officers_photos.py` — `about.html` 의 `<!-- OFFICERS:START/END -->`·`<!-- LAY:START/END -->` 사이를 다시 쓴다. 사진 로딩 실패 시 이름 자리표(`.ostaff-fb`).
  - 예외 메모: 김향선 전도사 원본은 야외(하늘·난간) 배경 사진 — 새 방침(원본 배경 그대로)에 따라 그대로 쓴다.
- **풍경 배경 + 영문 레터링**: `#shepherd`·`#officers` 섹션에 생성 이미지 `assets/officers-bg-ministers.jpg`(MINISTERS)·`assets/officers-bg-fellows.jpg`(FELLOW WORKERS)를 깔고(`.abt-panel.sect::before` + 어두운 스크림 `::after`), 맨 위에 `GLOBAL VISION CHURCH` 작은 부제 + 굵은 큰 영문 단어(`.sect-en`, `aria-hidden`). 한국어 제목은 그대로 보인다.
- 「사역자 소개」는 **왼쪽 글(약력·학력·채널·저서) / 오른쪽 강의 사진** 좌우 배치(390px에서는 글 → 사진). 오른쪽 사진은 히어로 그림에서 따낸 상반신 누끼 `assets/pastor-hero.webp`(투명 webp, 537×666) — `tools/build_pastor_hero.py`(rembg `u2net_human_seg` + 가장자리 색 정리). CSS 마스크로 아래를 배경에 스며들게 하고, 섹션 오른쪽 끝에 붙인다.
- **「04 교회 안내」** — 히어로 그림에서 목사님 상반신과 문구를 지운 밤하늘 외관 그림 `assets/guide-bg.jpg`(`images --edit` 로 생성, 1276×768)를 섹션 전체에 full-bleed로 깔고, 상단에 「예배는 잃어버린 중심을 되찾는 것이다 – 박재용 목사 –」 문구, 그 아래 **유리 박스**(`.guide-glass`: 반투명·backdrop blur·은은한 테두리) 하나에 주소·소속·설립·오시는 길·문의·새가족·예배 시간 안내를 담는다. 외관 사진(`figure.g-photo`)·`.fit43` 흐림 배경은 없앴다.
- 스타일: `assets/officers.css`(about.html 전용 추가 스타일).

## 교회 연혁 연도별 페이지 · 사진 넣기 (2027-01-02)

- **원본은 `about.html` 「교회 연혁」 탭 하나** — 전체 연혁표(`.hist .hyear#yYYYY`, 21해 141건)는 그대로 두고, 연도 칩(`.ychips a`)이 `history-YYYY.html` 로 간다. 연혁 내용을 고친 뒤 다시 실행:
  `python3 tools/build_history_pages.py` → `history-1997.html` … `history-2027.html` (22개, 머리글·약관·푸터는 `about.html` 에서 그대로 가져옴 · 자료가 있는 마지막 해 다음부터 2027까지는 빈 해 페이지 「기록 준비 중」)
- **사진 자리**: 사진 파일은 `assets/history/<연도>/…`(예: `assets/history/1997/1997-03-23-GV청소년선교회-설립.jpg`)에 넣고, `admin-data/history-photos.js` 의 `window.HISTORY_PHOTOS["연도"]` 배열에 `{ "src": "assets/history/1997/파일.jpg", "cap": "설명" }` 을 적는다. **페이지를 다시 만들 필요 없이** 새로고침하면 `assets/history.js` 가 「YYYY년의 사진」 절에 그린다. 비어 있으면 「YYYY년에 대한 사진은 아직 없습니다」 안내. 자세한 규칙은 `assets/history/README.md`.
- 새 연도(예: 2028) 페이지: `tools/build_history_pages.py` 의 `OPEN_UNTIL` 을 올리거나 about.html에 그 해 연혁을 넣고 다시 실행. 사진 자료 파일에 그 해 열을 추가.
- 검증: `LD_LIBRARY_PATH=/workspace/.tools/chromelibs/root/usr/lib/x86_64-linux-gnu python3 tools/verify_history_pages.py local` (또는 `https://gvchurch.kr` 로 라이브) — 연도 페이지 22개·항목 분리·칩·이전/다음 해·사진 자리(빈 안내·주입 시 그림)·390px 넘침 0·콘솔 오류 0, about.html 연혁표·신창목 사임·중직자 목록.

## 자산
- `assets/pastor-official.jpg`(박재용 목사 공식 사진), `assets/church-exterior(-clean).jpg`(외관 — 좌우 아파트·전봇대 정리, images 편집), `assets/channel-qr-5.jpg`, `assets/main-video.mp4`(H.264 1280×720, 30초), `assets/yt/*.jpg`(유튜브 썸네일), `assets/btl/btl-app-*.jpg`, `assets/toon/*`, `assets/welcome-step1~3.jpg`, `assets/jubo/*`
- 글꼴·색: NanumSquare · 초록 `#0aa653` · 주보 펼침면(네이비 `#1c3f7a`, 크림 `#fffdf8`)

## 새 주보 올리기 (짧게)

1. **주간 JSON이 들어오면**(`work/hub-deploy/jubo-preview/data/YYYY-MM-DD.json` — `offering` 포함):
   - `python3 build/make_bulletin.py` → `jubo-data.js`(556→557회)
   - (발행본 이미지가 있으면) `build/make_jubo_images.py` → `assets/jubo/*`, `jubo-images.js`
   - `python3 build/make_admin_offering.py` → `admin-data/offering-enc.js` (헌금 내역 자동으로 한 주 추가)
2. **관리자 페이지에서 바로**: `admin.html` → 「주보 자료실」 → [+ 새 주보 올리기] → 양식 입력 → [임시 저장](이 브라우저에만 보임) → [JSON 내려받기]. 그 JSON 파일을 에스더에게 주면 1번 절차로 반영한다.
   - 급하게 한 건만 덧붙이려면: 받은 JSON의 `issue`를 `admin-data/jubo-extra.js`의 `issues` 배열에 넣는다(관리자 페이지에 바로 보임).
   - 헌금(성명)은 `admin-data/jubo-extra.js`에 적지 않는다(공개 파일). 같은 JSON의 `offering`을 `build/offering-extra.json` `days`에 넣고 `make_admin_offering.py`를 돌린다.
3. 지금 「주일 헌금 내역」은 **5주**(2026-11-22 ~ 2026-12-20). 옛 홈페이지 `gvch.kr/seclab_offering_board`에는 565편이 더 있으니 필요하면 같은 방법으로 옮긴다.

## 검증 (2026-12-26 밤 v6)
- 1440·390: 9개 페이지(홈·소개·예배·주보·선교·BTL·새가족·웹툰·관리자) 가로 넘침 0 · 콘솔 오류 0 · 404 0 · `02-0000-0000` 잔존 0
- 선교 소식: 두 탭 전환·`#status` 딥링크·연도 선택(2017 → 2건, 점 4곳, 지역 2곳) · UUPG 548편 필터·검색·상세 모달·`#13622` 딥링크 통과

## 검증 (2026-12-26)
- 1440·768·390: 가로 넘침 0(scrollWidth=뷰포트), 콘솔 오류 0, 404 0
- 주보: 2026-12-20/12-13 펼침면, 3D 책장 넘김(앞면↔뒷면), 모바일 6쪽 넘김, 555회 목록·연도 필터, 회차 클릭 이동
- 라이브 md5 일치(19개 파일), 라이브 Playwright 점검 통과
- 개인정보: 성도·교역자 실명(주보 데이터)·전화번호·이메일·헌금 명단 0건 — 단 about 중직자 탭의 교역자·섬김 담당 성함은 지시대로 주보 기준 반영(공개 동의 확인 필요)
- 관리자: 잠금 전 자료 노출 0(데이터 스크립트 요청 0) · 틀린 키 거부 · `CHURCH 0515` 통과 · 새 주보 임시 저장/새로고침 유지/지우기 · 헌금 5주(9구분 41명 등) · 주일 헌금은 **암호문**(AES-256-GCM, 키=관리자 키)으로만 배포된다
