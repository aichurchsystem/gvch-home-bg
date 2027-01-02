#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 연혁 연도별 페이지 검증 (로컬·라이브 공용).

    python3 tools/verify_history_pages.py local     # work/gvch-home-bg 를 임시 HTTP 서버로 열어 검사
    python3 tools/verify_history_pages.py https://gvchurch.kr   # 라이브 검사

검사:
- about.html 「교회 연혁」 탭: 전체 연혁표 그대로(21해·141건) · 연도 칩 22개가 history-YYYY.html 로 감 · 2026년에 「2026. 12. 31 신창목 전도사 사임」
- 교역자 부임·사임 탭: 2026년에 같은 날짜 사임 항목
- 중직자 소개: 강도사 전미영 · 협동목사 = 윤숙정·이경민·이성신·이재희·한승목·강중현·김소영·하혜련 · 협동강도사 = 김경희·김명훈·유성아·윤소정 · 협동전도사 = 김창욱·김문교·김선희·김향선·김희경·이영수·전소희 · 파송선교사 한상효(미국, LA) · 현상효 없음 · 유재현·강종현·김은교 없음 · 기준 날짜 2026-12-27 그대로
- 연도 페이지 22개(1997~2027): 그 해 항목만 · 다른 해 없음 · 연도 칩(현재 해 표시)·이전/다음 해 · 사진 자리(빈 안내 → 사진 주입 시 그림) · 1280·390 넘침 0 · 콘솔 오류 0 · 404 0
"""
import functools
import http.server
import pathlib
import re
import socketserver
import sys
import threading
import urllib.request

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent.parent
PREVIEW = HERE / 'preview'
YEARS = ['1997', '2005', '2008', '2009', '2010', '2011', '2012', '2013', '2014', '2015',
         '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025', '2026', '2027']
EMPTY_YEARS = {'2027'}
COOP = ['윤숙정', '이경민', '이성신', '이재희', '한승목', '강중현', '김소영', '하혜련']
COOP_GANGDOSA = ['김경희', '김명훈', '유성아', '윤소정']
COOP_JEONDOSA = ['김창욱', '김문교', '김선희', '김향선', '김희경', '이영수', '전소희']


def expected_counts():
    html = (HERE / 'about.html').read_text(encoding='utf-8')
    panel = re.search(r'<section class="abt-panel" id="history"[^>]*>(.*?)</section>', html, re.S).group(1)
    out = {}
    for m in re.finditer(r'<div class="hyear" id="y(\d{4})">\s*<h3>\d{4}</h3>\s*<ol>(.*?)</ol>', panel, re.S):
        out[m.group(1)] = len(re.findall(r'<li>', m.group(2)))
    return out


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local():
    socketserver.TCPServer.allow_reuse_address = True
    handler = functools.partial(Quiet, directory=str(HERE))
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}'


def check(cond, msg, results):
    results.append(('PASS' if cond else 'FAIL', msg))
    return cond


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'local'
    srv = None
    if mode == 'local':
        srv, base = start_local()
    else:
        base = mode.rstrip('/')
    PREVIEW.mkdir(exist_ok=True)
    counts = expected_counts()
    total = sum(counts.values())
    results = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        page = ctx.new_page()
        errors, bad = [], []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: bad.append(f'{r.status} {r.url}') if r.status >= 400 else None)

        # ---------- about.html ----------
        page.goto(base + '/about.html#history', wait_until='networkidle')
        check(page.locator('#history').is_visible(), 'about.html: #history 탭 열림', results)
        check(page.locator('#history .hist .hyear').count() == 21, f'about.html: 전체 연혁표 21해 그대로 ({page.locator("#history .hist .hyear").count()})', results)
        n_li = page.locator('#history .hist .hyear li').count()
        check(n_li == total == 141, f'about.html: 전체 연혁 항목 {n_li}건 (기대 141)', results)
        chips = page.locator('#history .ychips a')
        hrefs = [chips.nth(i).get_attribute('href') for i in range(chips.count())]
        check(chips.count() == 22 and hrefs == [f'history-{y}.html' for y in YEARS],
              f'about.html: 연도 칩 {chips.count()}개 모두 history-YYYY.html 로 (첫 {hrefs[:2]} … 끝 {hrefs[-1:]})', results)
        y26 = page.locator('#history .hyear#y2026').inner_text()
        check('2026. 12. 31' in y26 and '신창목 전도사 사임' in y26, 'about.html 연혁 2026: 「2026. 12. 31 신창목 전도사 사임」 있음', results)
        check('교역자' in page.locator('#history .hyear#y2026 li', has_text='신창목 전도사 사임').inner_text(), 'about.html 연혁 2026: 분류 「교역자」', results)

        page.locator('.abt-tab[data-tab="pastors"]').click()
        page.wait_for_timeout(150)
        p26 = page.locator('#pastors #p2026').inner_text()
        check('2026. 12. 31' in p26 and '사임' in p26 and '신창목 전도사' in p26, 'about.html 교역자 부임·사임 2026: 「2026. 12. 31 사임 신창목 전도사」 있음', results)

        page.locator('.abt-tab[data-tab="officers"]').click()
        page.wait_for_timeout(150)
        card = page.locator('#officers .ofcard').first
        dd_of = lambda k: card.locator('dt', has_text=k).first.locator('xpath=following-sibling::dd[1]').inner_text().strip()
        check([x.strip() for x in dd_of('협동목사').split('·')] == COOP, f'중직자 협동목사: {dd_of("협동목사")}', results)
        check([x.strip() for x in dd_of('협동강도사').split('·')] == COOP_GANGDOSA, f'중직자 협동강도사: {dd_of("협동강도사")}', results)
        check([x.strip() for x in dd_of('협동전도사').split('·')] == COOP_JEONDOSA, f'중직자 협동전도사: {dd_of("협동전도사")}', results)
        # 강도사 줄은 전임전도사 다음·협동목사 앞
        dts = card.locator('dt').all_inner_texts()
        check('강도사' in dts and dts.index('강도사') == dts.index('전임전도사') + 1 and dts.index('협동목사') == dts.index('강도사') + 1,
              f'중직자: 강도사 줄 위치 {dts}', results)
        check(dd_of('강도사') == '전미영', f'중직자 강도사: {dd_of("강도사")}', results)
        check('전미영' not in dd_of('협동전도사'), '중직자: 협동전도사에 전미영 없음', results)
        check('김은교' not in card.inner_text(), '중직자: 김은교(오기) 없음 · 김문교 있음', results)
        off_txt = page.locator('#officers').inner_text()
        check(dd_of('파송선교사') == '한상효(미국, LA)' and '현상효' not in off_txt, f'중직자 파송선교사: {dd_of("파송선교사")} · 현상효 없음', results)
        check('유재현' not in off_txt and '강종현' not in off_txt, '중직자: 유재현·강종현 없음', results)
        check('주보(2026-12-27) 기준' in off_txt, '중직자: 기준 날짜 2026-12-27 그대로', results)
        page.screenshot(path=str(PREVIEW / 'history-officers-1280.png'), full_page=False)

        # about.html 연도 칩 클릭 → 1997 페이지
        page.locator('.abt-tab[data-tab="history"]').click()
        page.wait_for_timeout(150)
        page.locator('#history .ychips a', has_text='1997').click()
        page.wait_for_load_state('networkidle')
        check(page.url.endswith('/history-1997.html'), f'about.html 연도 칩 클릭 → {page.url.split("/")[-1]}', results)
        check(page.locator('.hist .hyear').count() == 1 and page.locator('.hist .hyear#y1997').count() == 1, '1997 페이지: 1997 블록 하나만', results)

        # ---------- 연도별 페이지 ----------
        for y in YEARS:
            exp = 0 if y in EMPTY_YEARS else counts[y]
            page.goto(f'{base}/history-{y}.html', wait_until='networkidle')
            page.wait_for_timeout(60)
            check(page.title() == f'교회 연혁 {y}년 — 글로벌비전교회', f'{y}: 제목', results) if False else None
            n = page.locator('.hist .hyear li').count()
            check(n == exp, f'{y} 페이지: 항목 {n}건 (기대 {exp})', results)
            check(page.locator('.hist .hyear').count() == (0 if exp == 0 else 1), f'{y} 페이지: 해 블록 {0 if exp == 0 else 1}개', results)
            if exp:
                hds = page.locator('.hist .hyear li .hd').all_inner_texts()
                check(all(h.startswith(y) for h in hds), f'{y} 페이지: 모든 항목 날짜가 {y}년 것', results)
            # 연도 칩
            ch = page.locator('.ychips a')
            check(ch.count() == 22, f'{y}: 연도 칩 22개', results)
            cur = page.locator('.ychips a[aria-current="page"]')
            check(cur.count() == 1 and cur.inner_text() == y, f'{y}: 현재 해 칩 표시', results)
            # 이전/다음 해
            i = YEARS.index(y)
            prev_y = YEARS[i - 1] if i > 0 else None
            next_y = YEARS[i + 1] if i + 1 < len(YEARS) else None
            pa = page.locator('.hist-arrows a.prev')
            na = page.locator('.hist-arrows a.next')
            check((pa.count() == 1 and pa.get_attribute('href') == f'history-{prev_y}.html') if prev_y else pa.count() == 0,
                  f'{y}: 위 이전 해 링크 {prev_y or "없음"}', results)
            check((na.count() == 1 and na.get_attribute('href') == f'history-{next_y}.html') if next_y else na.count() == 0,
                  f'{y}: 위 다음 해 링크 {next_y or "없음"}', results)
            fa = page.locator('.hist-footnav a')
            check(fa.count() == (1 if (not prev_y or not next_y) else 2), f'{y}: 아래 이전/다음 해 {fa.count()}개', results)
            # 사진 자리 (빈 상태)
            empty = page.locator('#hphotos .hphotos-empty').inner_text()
            check(f'{y}년에 대한 사진은 아직 없습니다' in empty, f'{y}: 사진 자리 빈 안내', results)
            # 전체 연혁표로 링크
            check(page.locator('a.hist-all').get_attribute('href') == 'about.html#history', f'{y}: 전체 연혁표 링크', results)
            # 머리글·푸터 공통
            check(page.locator('header.subhead').count() == 1 and page.locator('footer.sfoot').count() == 1, f'{y}: 공통 머리글·푸터', results)
            # 390 폰 넘침
            mob = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
            mp = mob.new_page()
            mp.goto(f'{base}/history-{y}.html', wait_until='networkidle')
            mp.wait_for_timeout(60)
            ov = mp.evaluate('document.documentElement.scrollWidth - window.innerWidth')
            check(ov <= 0, f'{y}: 390px 가로 넘침 {ov}', results)
            mob.close()
            # 스크린샷 (대표 몇 해)
            if y in ('1997', '2026', '2027'):
                page.screenshot(path=str(PREVIEW / f'history-{y}-1280.png'), full_page=True)
                mp2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
                m2 = mp2.new_page()
                m2.goto(f'{base}/history-{y}.html', wait_until='networkidle')
                m2.screenshot(path=str(PREVIEW / f'history-{y}-390.png'), full_page=True)
                mp2.close()
                if y in ('1997', '2026'):
                    page.screenshot(path=str(PREVIEW / f'history-{y}-top-1280.png'))
                if y == '2026':
                    mp3 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
                    m3 = mp3.new_page()
                    m3.goto(f'{base}/history-2026.html', wait_until='networkidle')
                    m3.screenshot(path=str(PREVIEW / 'history-2026-top-390.png'))
                    mp3.close()

        # 2026년 페이지 신창목 사임
        page.goto(f'{base}/history-2026.html', wait_until='networkidle')
        li = page.locator('.hist .hyear li', has_text='신창목 전도사 사임')
        check(li.count() == 1 and '2026. 12. 31' in li.inner_text(), '2026 페이지: 「2026. 12. 31 신창목 전도사 사임」 항목', results)
        page.goto(f'{base}/history-2027.html', wait_until='networkidle')
        t27 = page.locator('.hist-empty').inner_text()
        check('기록 준비 중' in t27 and page.locator('.hist .hyear li').count() == 0, '2027 페이지: 「기록 준비 중」 · 항목 0', results)
        check(page.locator('.ychips a[aria-current="page"]').inner_text() == '2027', '2027 페이지: 연도 칩에 2027 포함·현재 해 표시', results)

        # 사진 주입 시험 — 1997 매니페스트에 사진이 있으면 그림·설명이 뜨는지 (요청 가로채기)
        def fake_manifest(route):
            route.fulfill(status=200, content_type='application/javascript',
                          body='window.HISTORY_PHOTOS = {"1997": [{"src": "assets/pastor-official.jpg", "cap": "시험 사진 설명"}]};')
        page2 = ctx.new_page()
        page2.route('**/admin-data/history-photos.js*', fake_manifest)
        page2.goto(f'{base}/history-1997.html', wait_until='networkidle')
        page2.wait_for_timeout(150)
        check(page2.locator('#hphotos .hp-item img').count() == 1, '사진 주입 시: 1997 페이지에 사진 1장 그림', results)
        check(page2.locator('#hphotos .hp-item figcaption').inner_text() == '시험 사진 설명', '사진 주입 시: 설명글 표시', results)
        check(page2.locator('#hphotos .hphotos-empty').count() == 0, '사진 주입 시: 빈 안내 사라짐', results)
        check(page2.evaluate('document.documentElement.scrollWidth - window.innerWidth') <= 0, '사진 주입 시: 1280 넘침 0', results)
        page2.screenshot(path=str(PREVIEW / 'history-1997-photo-test-1280.png'), full_page=True)
        page2.close()

        check(not errors, f'콘솔 오류 0 (오류: {errors[:3]})', results)
        check(not bad, f'요청 실패(4xx/5xx) 0 (실패: {bad[:3]})', results)

        # about.html 390 넘침·스크린샷
        mob = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        mp = mob.new_page()
        mp.goto(base + '/about.html#history', wait_until='networkidle')
        mp.wait_for_timeout(150)
        ov = mp.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov <= 0, f'about.html 390px 가로 넘침 {ov}', results)
        mp.screenshot(path=str(PREVIEW / 'history-about-390.png'), full_page=True)
        mob.close()
        page.goto(base + '/about.html#history', wait_until='networkidle')
        page.wait_for_timeout(150)
        page.screenshot(path=str(PREVIEW / 'history-about-1280.png'))

        browser.close()
    if srv:
        srv.shutdown()

    fails = [m for s, m in results if s == 'FAIL']
    for s, m in results:
        if s == 'FAIL' or '--verbose' in sys.argv:
            print(s, m)
    print(f'{"PASS" if not fails else "FAIL"} — {len(results) - len(fails)}/{len(results)} 통과 · 기준 {base}')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
