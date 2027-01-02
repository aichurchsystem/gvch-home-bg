#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — about.html 「교회 연혁」을 연도별 개별 페이지(history-YYYY.html)로 나눈다.

- 원본은 about.html 의 「교회 연혁」 탭(`<section id="history">` 안 `.hist .hyear#yYYYY`) 하나뿐이다.
  여기의 연도 블록을 그대로 옮겨 `history-1997.html` … `history-2027.html` 을 만든다(손으로 베껴 쓰지 않는다).
- 머리글(`<header class="subhead">`)·약관·푸터(`<div class="legal">…</footer>`)는 about.html 에서 그대로 가져와
  상한(上項)이 어긋나지 않게 한다.
- 마지막 해 다음부터 OPEN_UNTIL(2027)까지는 자료가 없어도 빈 해 페이지를 만들어 둔다(「기록 준비 중」).
- 사진 자리: 각 페이지의 「YYYY년의 사진」 절이 admin-data/history-photos.js 의 window.HISTORY_PHOTOS[연도] 를 읽는다.
  자료 파일이 없으면 빈 견본(모든 해 [])을 한 번만 만들어 두고, 이미 있으면 건드리지 않는다.

쓰기: python3 tools/build_history_pages.py   (work/gvch-home-bg 기준)
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
ABOUT = HERE / 'about.html'
PHOTOS_JS = HERE / 'admin-data' / 'history-photos.js'
OPEN_UNTIL = 2027          # 이 해까지는 빈 해라도 페이지를 열어 둔다
SUB_CSS_V = '20261231a'    # about.html 이 쓰는 sub.css 판과 같게
HIST_CSS_V = '20270102a'
HIST_JS_V = '20270102a'
PHOTOS_JS_V = '20270102a'

CAMERA_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
              'stroke-linecap="round" stroke-linejoin="round">'
              '<rect x="3" y="6.5" width="18" height="13.5" rx="2.5"/>'
              '<path d="M8 6.5 9.4 4h5.2L16 6.5"/><circle cx="12" cy="13.2" r="3.6"/></svg>')


def parse_about(html):
    """about.html 에서 머리글·푸터·연혁 연도 블록을 뽑는다."""
    m = re.search(r'(<header class="subhead">.*?</header>)', html, re.S)
    if not m:
        raise SystemExit('about.html: <header class="subhead"> 를 찾지 못했습니다')
    header = m.group(1).rstrip()

    m = re.search(r'(<div class="legal">.*?</footer>)', html, re.S)
    if not m:
        raise SystemExit('about.html: <div class="legal">…</footer> 를 찾지 못했습니다')
    footer = m.group(1).rstrip()

    m = re.search(r'<section class="abt-panel" id="history"[^>]*>(.*?)</section>', html, re.S)
    if not m:
        raise SystemExit('about.html: id="history" 절을 찾지 못했습니다')
    hist = m.group(1)

    years = {}
    for ym in re.finditer(r'<div class="hyear" id="y(\d{4})">\s*<h3>\d{4}</h3>\s*<ol>(.*?)</ol>\s*</div>', hist, re.S):
        y = ym.group(1)
        items = [it.strip() for it in re.findall(r'<li>.*?</li>', ym.group(2), re.S)]
        years[y] = items
    if not years:
        raise SystemExit('about.html: 연혁 연도 블록(.hyear#yYYYY)을 찾지 못했습니다')
    return header, footer, years


def page_years(data_years):
    """자료가 있는 해 + 마지막 해 다음부터 OPEN_UNTIL 까지."""
    ys = sorted(int(y) for y in data_years)
    out = list(ys)
    last = ys[-1]
    for y in range(last + 1, max(last, OPEN_UNTIL) + 1):
        out.append(y)
    return [str(y) for y in out]


def chips_html(all_years, cur):
    out = ['    <nav class="ychips" aria-label="연도별 연혁 페이지">']
    for y in all_years:
        if y == cur:
            out.append(f'      <a href="history-{y}.html" class="on" aria-current="page">{y}</a>')
        else:
            out.append(f'      <a href="history-{y}.html">{y}</a>')
    out.append('    </nav>')
    return '\n'.join(out)


def build_page(y, items, all_years, header, footer):
    i = all_years.index(y)
    prev_y = all_years[i - 1] if i > 0 else None
    next_y = all_years[i + 1] if i + 1 < len(all_years) else None
    n = len(items)

    if n:
        title = f'교회 연혁 {y}년 — 글로벌비전교회'
        desc = f'글로벌비전교회 교회 연혁 {y}년 — 그 해의 기록 {n}건과 사진'
        plead = f'글로벌비전교회가 걸어온 {y}년의 기록입니다. 그 해에 대한 사진도 이곳에 함께 모입니다.'
        block_p = f'그 해에 남긴 연혁 {n}건'
        body_block = (
            '    <div class="hist hist-single">\n'
            f'      <div class="hyear" id="y{y}">\n'
            '        <ol>\n'
            + '\n'.join('          ' + it for it in items) + '\n'
            '        </ol>\n'
            '      </div>\n'
            '    </div>'
        )
    else:
        title = f'교회 연혁 {y}년 — 글로벌비전교회'
        desc = f'글로벌비전교회 교회 연혁 {y}년 — 기록 준비 중'
        plead = f'{y}년부터의 연혁은 새로 기록을 쌓아 갑니다. 그 해에 대한 사진도 이곳에 함께 모입니다.'
        block_p = '아직 기록이 올라오지 않았습니다'
        body_block = (
            f'    <div class="hist-empty"><strong>{y}년 연혁은 기록 준비 중입니다</strong>'
            f'<span>{y}년의 새 기록이 준비되는 대로 이곳에 올라옵니다.</span></div>'
        )

    arrows = []
    if prev_y:
        arrows.append(f'        <a class="prev" href="history-{prev_y}.html" rel="prev"><small>이전 해</small>← {prev_y}년</a>')
    if next_y:
        arrows.append(f'        <a class="next" href="history-{next_y}.html" rel="next"><small>다음 해</small>{next_y}년 →</a>')
    arrows_html = '\n'.join(arrows)

    foot = []
    if prev_y:
        foot.append(f'    <a class="hn-prev" href="history-{prev_y}.html" rel="prev"><span aria-hidden="true">←</span>'
                    f'<span class="hn-t"><small>이전 해</small>{prev_y}년</span></a>')
    if next_y:
        foot.append(f'    <a class="hn-next" href="history-{next_y}.html" rel="next">'
                    f'<span class="hn-t"><small>다음 해</small>{next_y}년</span><span aria-hidden="true">→</span></a>')
    foot_html = '\n'.join(foot)

    return f'''<!doctype html>
<!-- 자동 생성: tools/build_history_pages.py — about.html 「교회 연혁」에서 {y}년만 나눠 만든 페이지.
     손으로 고치지 말고 about.html 을 고친 뒤 이 스크립트를 다시 실행한다. -->
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffffff">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" type="image/png" href="favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/moonspam/NanumSquare@1.0/nanumsquare.css">
<link rel="stylesheet" href="assets/sub.css?v={SUB_CSS_V}">
<link rel="stylesheet" href="assets/history.css?v={HIST_CSS_V}">
</head>
<body>
{header}
<section class="phero hist-hero">
  <div class="wrap">
    <p class="crumb"><a href="index.html">홈</a><span>›</span><a href="about.html#history">교회 소개</a><span>›</span>교회 연혁</p>
    <h1>교회 연혁 <b>{y}년</b></h1>
    <p class="plead">{plead}</p>
  </div>
</section>
<main class="pwrap wrap hist-page">
  <div class="hist-top">
    <a class="hist-all" href="about.html#history">← 전체 연혁표 보기</a>
    <nav class="hist-arrows" aria-label="이전·다음 해">
{arrows_html}
    </nav>
  </div>
{chips_html(all_years, y)}

  <section class="pblock hist-yearblock" aria-labelledby="hist-year-h">
    <div class="pblock-head"><span class="num">연혁</span><h2 id="hist-year-h">{y}년의 기록</h2><p>{block_p}</p></div>
{body_block}
  </section>

  <section class="pblock hphoto-block" aria-labelledby="hist-photo-h">
    <div class="pblock-head"><span class="num">사진</span><h2 id="hist-photo-h">{y}년의 사진</h2><p>그 해 연혁에 남은 사진이 이곳에 모입니다</p></div>
    <div class="hphotos" id="hphotos" data-year="{y}">
      <div class="hphotos-empty">
        <span class="hp-ico" aria-hidden="true">{CAMERA_SVG}</span>
        <strong>{y}년에 대한 사진은 아직 없습니다</strong>
        <span>사진이 준비되면 이 해의 사진이 이곳에 보입니다.</span>
      </div>
    </div>
  </section>

  <nav class="hist-footnav" aria-label="이전·다음 해">
{foot_html}
  </nav>
</main>
{footer}
<script src="admin-data/history-photos.js?v={PHOTOS_JS_V}"></script>
<script src="assets/history.js?v={HIST_JS_V}"></script>
</body>
</html>
'''


def seed_photos_js(years):
    if PHOTOS_JS.exists():
        return False
    lines = [
        '/* 글로벌비전교회 「교회 연혁」 — 연도별 사진 자료 (window.HISTORY_PHOTOS).',
        '   사진 파일은 assets/history/<연도>/ 폴더에 넣고(예: assets/history/1997/1997-03-23-GV설립.jpg),',
        '   아래 그 해 배열에 { "src": "assets/history/1997/파일이름.jpg", "cap": "사진 설명" } 을 적는다.',
        '   cap 은 설명글(없어도 됨). 페이지는 tools/build_history_pages.py 로 다시 만들 필요 없이',
        '   새로고침하면 바로 보인다(history-<연도>.html 의 「<연도>년의 사진」 절).',
        '   배열이 비어 있으면 「<연도>년에 대한 사진은 아직 없습니다」 안내가 보인다. */',
        'window.HISTORY_PHOTOS = {',
    ]
    for i, y in enumerate(years):
        comma = ',' if i < len(years) - 1 else ''
        lines.append(f'  "{y}": []{comma}')
    lines.append('};')
    lines.append('')
    PHOTOS_JS.parent.mkdir(parents=True, exist_ok=True)
    PHOTOS_JS.write_text('\n'.join(lines), encoding='utf-8')
    return True


def main():
    html = ABOUT.read_text(encoding='utf-8')
    header, footer, data = parse_about(html)
    all_years = page_years(data.keys())
    total = sum(len(v) for v in data.values())

    for y in all_years:
        items = data.get(y, [])
        page = build_page(y, items, all_years, header, footer)
        (HERE / f'history-{y}.html').write_text(page, encoding='utf-8')

    seeded = seed_photos_js(all_years)
    print(f'연도 페이지 {len(all_years)}개 생성: ' + ', '.join(all_years))
    print(f'연혁 항목 {total}건 (자료 있는 해 {len(data)}개, 빈 해 {len(all_years) - len(data)}개)')
    print('admin-data/history-photos.js: ' + ('새로 만듦' if seeded else '기존 유지'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
