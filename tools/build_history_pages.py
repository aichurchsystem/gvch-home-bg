#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — about.html 「교회 연혁」을 연도별 개별 페이지(history-YYYY.html)로 나눈다.

- 원본은 about.html 의 「교회 연혁」 탭(`<section id="history">` 안 `.hist .hyear#yYYYY`) 하나뿐이다.
  여기의 연도 블록을 그대로 옮겨 `history-1997.html` … `history-2027.html` 을 만든다(손으로 베껴 쓰지 않는다).
- 머리글(`<header class="subhead">`)·약관·푸터(`<div class="legal">…</footer>`)는 about.html 에서 그대로 가져온다.
- **항목별 사진 자리(2027-01-02)**: 연혁 항목(li)마다 고유 항목 키(날짜+그날의 순번, 예 `2005-04-11-1`)를 붙이고
  `<li data-hkey="키"> … <div class="hitem-ph" data-ph="키">사진 준비 중</div></li>` 를 넣는다.
  사진은 서버(Worker `historyPhotos`)에서 항목 키로 읽어 assets/history.js 가 그 자리에 그린다.
  관리 화면(admin.html 「교회 연혁 사진」)이 쓰는 목록은 `admin-data/history-items.js` 로 함께 쓴다.
- 마지막 해 다음부터 OPEN_UNTIL(2027)까지는 자료가 없어도 빈 해 페이지를 만들어 둔다(「기록 준비 중」).

쓰기: python3 tools/build_history_pages.py   (work/gvch-home-bg 기준)
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
ABOUT = HERE / 'about.html'
ITEMS_JS = HERE / 'admin-data' / 'history-items.js'
OPEN_UNTIL = 2027          # 이 해까지는 빈 해라도 페이지를 열어 둔다
SUB_CSS_V = '20261231a'    # about.html 이 쓰는 sub.css 판과 같게
HIST_CSS_V = '20270102c'
HIST_JS_V = '20270102c'


def parse_about(html):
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
        raw = re.findall(r'<li>.*?</li>', ym.group(2), re.S)
        items, used = [], {}
        for li in raw:
            li = li.strip()
            d = re.search(r'<span class="hd">(.*?)</span>', li)
            c = re.search(r'<span class="hc">(.*?)</span>', li)
            t = re.search(r'<strong>(.*?)</strong>', li)
            p = re.search(r'<p[^>]*>(.*?)</p>', li, re.S)
            date = re.sub(r'<[^>]+>', '', d.group(1)).strip() if d else y
            cat = re.sub(r'<[^>]+>', '', c.group(1)).strip() if c else ''
            title = re.sub(r'<[^>]+>', '', t.group(1)).strip() if t else ''
            desc = re.sub(r'<[^>]+>', '', p.group(1)).strip() if p else ''
            key = item_key(date, y, used)
            items.append({'key': key, 'date': date, 'cat': cat, 'title': title, 'desc': desc, 'raw': li})
        years[y] = items
    if not years:
        raise SystemExit('about.html: 연혁 연도 블록(.hyear#yYYYY)을 찾지 못했습니다')
    return header, footer, years


def item_key(date_text, year, used):
    """날짜 글('2005. 4. 11' 등) → 항목 키 'YYYY-MM-DD-n'. 같은 날짜가 여럿이면 n 이 1부터 늘어난다."""
    nums = re.findall(r'\d+', date_text)
    y = nums[0] if len(nums) > 0 else year
    m = int(nums[1]) if len(nums) > 1 else 0
    d = int(nums[2]) if len(nums) > 2 else None
    base = f'{y}-{m:02d}' + (f'-{d:02d}' if d is not None else '')
    used[base] = used.get(base, 0) + 1
    return f'{base}-{used[base]}'


def page_years(data_years):
    ys = sorted(int(y) for y in data_years)
    out = list(ys)
    for y in range(ys[-1] + 1, max(ys[-1], OPEN_UNTIL) + 1):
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


def item_html(it):
    raw = it['raw']
    slot = f'<div class="hitem-ph" data-ph="{it["key"]}"><span class="hip-empty">사진 준비 중</span></div>'
    li = raw.replace('<li>', f'<li data-hkey="{it["key"]}">', 1)
    li = li[:-5] + slot + '</li>' if li.endswith('</li>') else li + slot
    return li


def build_page(y, items, all_years, header, footer):
    i = all_years.index(y)
    prev_y = all_years[i - 1] if i > 0 else None
    next_y = all_years[i + 1] if i + 1 < len(all_years) else None
    n = len(items)

    if n:
        title = f'교회 연혁 {y}년 — 글로벌비전교회'
        desc = f'글로벌비전교회 교회 연혁 {y}년 — 그 해의 기록 {n}건과 항목별 사진'
        plead = f'글로벌비전교회가 걸어온 {y}년의 기록입니다. 항목마다 그 일에 맞는 사진이 함께 걸립니다.'
        block_p = f'그 해에 남긴 연혁 {n}건'
        body_block = (
            '    <div class="hist hist-single">\n'
            f'      <div class="hyear" id="y{y}">\n'
            '        <ol>\n'
            + '\n'.join('          ' + item_html(it) for it in items) + '\n'
            '        </ol>\n'
            '      </div>\n'
            '    </div>'
        )
    else:
        title = f'교회 연혁 {y}년 — 글로벌비전교회'
        desc = f'글로벌비전교회 교회 연혁 {y}년 — 기록 준비 중'
        plead = f'{y}년부터의 연혁은 새로 기록을 쌓아 갑니다.'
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
    foot = []
    if prev_y:
        foot.append(f'    <a class="hn-prev" href="history-{prev_y}.html" rel="prev"><span aria-hidden="true">←</span>'
                    f'<span class="hn-t"><small>이전 해</small>{prev_y}년</span></a>')
    if next_y:
        foot.append(f'    <a class="hn-next" href="history-{next_y}.html" rel="next">'
                    f'<span class="hn-t"><small>다음 해</small>{next_y}년</span><span aria-hidden="true">→</span></a>')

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
{chr(10).join(arrows)}
    </nav>
  </div>
{chips_html(all_years, y)}

  <section class="pblock hist-yearblock" aria-labelledby="hist-year-h">
    <div class="pblock-head"><span class="num">연혁</span><h2 id="hist-year-h">{y}년의 기록</h2><p>{block_p}</p></div>
{body_block}
  </section>

  <nav class="hist-footnav" aria-label="이전·다음 해">
{chr(10).join(foot)}
  </nav>
</main>
{footer}
<script src="assets/history.js?v={HIST_JS_V}"></script>
</body>
</html>
'''


def items_js(all_years, data):
    obj = {'generated': '2027-01-02', 'years': all_years,
           'items': {y: [{k: it[k] for k in ('key', 'date', 'cat', 'title', 'desc')} for it in data.get(y, [])] for y in all_years}}
    body = json.dumps(obj, ensure_ascii=False, indent=1)
    return ('/* 글로벌비전교회 교회 연혁 항목 목록 — tools/build_history_pages.py 가 about.html 에서 만들어 낸다.\n'
            '   admin.html 「교회 연혁 사진」 탭과 항목별 사진 키가 이 목록을 쓴다. 손으로 고치지 말 것. */\n'
            'window.HISTORY_ITEMS = ' + body + ';\n')


def main():
    html = ABOUT.read_text(encoding='utf-8')
    header, footer, data = parse_about(html)
    all_years = page_years(data.keys())
    total = sum(len(v) for v in data.values())

    for y in all_years:
        items = data.get(y, [])
        (HERE / f'history-{y}.html').write_text(build_page(y, items, all_years, header, footer), encoding='utf-8')

    ITEMS_JS.parent.mkdir(parents=True, exist_ok=True)
    ITEMS_JS.write_text(items_js(all_years, data), encoding='utf-8')
    print(f'연도 페이지 {len(all_years)}개 생성: ' + ', '.join(all_years))
    print(f'연혁 항목 {total}건 (항목별 사진 키 {total}개) · admin-data/history-items.js 갱신')
    return 0


if __name__ == '__main__':
    sys.exit(main())
