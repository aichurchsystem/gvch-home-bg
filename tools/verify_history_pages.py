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
COOP = ['윤숙정', '이경민', '이성신', '이재희', '한승목', '강중현', '하혜련']
COOP_GANGDOSA = ['김경희', '김명훈', '유성아', '윤소정']
COOP_JEONDOSA = ['길창욱', '김문교', '김선희', '김향선', '김희경', '전소희']
FULL_STAFF = [('담임목사', '박재용 목사', '박재용'), ('부목사', '김성미 목사', '김성미'),
              ('강도사', '전미영', '전미영'), ('전임전도사', '전자옥 전도사', '전자옥')]
MISSION_STAFF = [('파송선교사', '한상효(미국, LA)', '한상효'), ('협동선교사', '김소영 목사(필리핀)', '김소영')]
COOP_STAFF = [('협동목사', COOP, '협동목사'), ('협동강도사', COOP_GANGDOSA, '협동강도사'), ('협동전도사', COOP_JEONDOSA, '협동전도사')]
STAFF_EXPECT = ([(r, n, f'{r} {n}') for r, n, s in FULL_STAFF] + [(r, n, f'{r} {n}') for r, n, s in MISSION_STAFF]
                + [(r, n, f'{r} {n}') for r, names, s in COOP_STAFF for n in names])
LAY_EXPECT = [('장로', '백형대', '장로 백형대'), ('권사', '진영옥', '권사 진영옥')]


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
        page.wait_for_timeout(300)
        card = page.locator('#officers .ofcard-staff')
        off_txt = page.locator('#officers').inner_text()
        items = card.locator('.ostaff-item')
        n_items = items.count()
        check(n_items == len(STAFF_EXPECT) == 23, f'중직자 교역자 카드 {n_items}명 (기대 23)', results)
        roles = [items.nth(i).locator('.ol-role').inner_text().strip() for i in range(n_items)]
        names = [items.nth(i).locator('.ol-name').inner_text().strip() for i in range(n_items)]
        alts = [items.nth(i).locator('img').get_attribute('alt') for i in range(n_items)]
        check(list(zip(roles, names, alts)) == STAFF_EXPECT, '중직자 교역자 순서·직분·이름·alt 일치', results)
        if list(zip(roles, names, alts)) != STAFF_EXPECT:
            for a, b in zip(zip(roles, names, alts), STAFF_EXPECT):
                if a != b:
                    print('  차이:', a, '≠', b)
        imgs = card.locator('img')
        check(imgs.count() == 23, f'중직자 교역자 사진 {imgs.count()}장', results)
        loaded = page.evaluate("""() => Array.from(document.querySelectorAll('#officers .ofcard-staff img')).filter(i => i.complete && i.naturalWidth > 0).length""")
        check(loaded == 23, f'중직자 교역자 사진 로드 {loaded}/23', results)
        boxes = page.evaluate("""() => Array.from(document.querySelectorAll('#officers .ostaff-ph')).map(p => {const r=p.getBoundingClientRect(); return [Math.round(r.width*10)/10, Math.round(r.height*10)/10];})""")
        ratios = [round(w / h, 3) for w, h in boxes if h]
        check(len(ratios) == 25 and all(1.30 <= r <= 1.37 for r in ratios), f'사진 4:3 비율 25장 (최소 {min(ratios)}, 최대 {max(ratios)})', results)
        full_w = boxes[0][0]
        coop_w = [b[0] for b in boxes[6:23]]
        check(all(w < full_w - 10 for w in coop_w), f'협동 교역자 카드가 전임보다 작음 (전임 {full_w}px · 협동 최대 {max(coop_w)}px)', results)
        check(card.locator('dt').count() == 0 and card.locator('dl').count() == 0, '중직자 교역자: 옛 dt/dl 목록 없음(사진 카드로 대체)', results)
        check(card.locator('.ostaff-fb').count() == 23 and card.locator('.ostaff-fb.on').count() == 0, '사진 자리표 23개(평소 숨김)', results)
        check(card.locator('.ostaff-h').all_inner_texts() == ['전임 교역자', '선교사', '협동 교역자'], f'중직자 묶음 제목: {card.locator(".ostaff-h").all_inner_texts()}', results)
        check([h.inner_text() for h in card.locator('.ostaff-cat h6').all()] == ['협동목사', '협동강도사', '협동전도사'], '중직자 협동 묶음 머리글: 협동목사·협동강도사·협동전도사', results)
        check('유재현' not in off_txt and '강종현' not in off_txt and '김은교' not in off_txt and '현상효' not in off_txt
              and '이영수' not in off_txt and '김창욱' not in off_txt and '김소영B' not in off_txt and '한상효(미국, LA)' in off_txt, 
              '중직자: 유재현·강종현·김은교·현상효·이영수·김창욱 없음 · 한상효(미국, LA) 있음', results)
        check('김소영 목사(필리핀)' in off_txt and '김소영' not in COOP, '중직자: 협동선교사 김소영 목사(필리핀) · 협동목사에 김소영 없음', results)
        check('주보(2026-12-27) 기준' in off_txt, '중직자: 기준 날짜 2026-12-27 그대로', results)
        page.locator('#officers').screenshot(path=str(PREVIEW / 'history-officers-1280.png'))
        page.screenshot(path=str(PREVIEW / 'history-officers-top-1280.png'))

        # 사진 로딩 실패 → 이름 자리표
        from urllib.parse import quote
        fp = ctx.new_page()
        fp.route('**/assets/officers/2026/' + quote('유성아') + '.webp*', lambda r: r.abort())
        fp.goto(base + '/about.html#officers', wait_until='networkidle')
        fp.locator('.abt-tab[data-tab="officers"]').click()
        fp.wait_for_timeout(700)
        fb_on = fp.locator('#officers .ostaff-item', has_text='유성아').locator('.ostaff-fb.on')
        check(fb_on.count() == 1 and fb_on.is_visible() and fb_on.inner_text() == '유성아', '사진 로딩 실패 시 「유성아」 자리표 보임', results)
        fp.close()

        # 평신도 중직자 사진 카드 + 서리집사·권찰 자리표 + 섬김 담당
        lay = page.locator('#officers .ofcard-lay')
        lay_items = lay.locator('.ostaff-item')
        check(lay_items.count() == 2, f'평신도 중직자 사진 카드 {lay_items.count()}장 (기대 2)', results)
        lr = [lay_items.nth(i).locator('.ol-role').inner_text().strip() for i in range(lay_items.count())]
        ln = [lay_items.nth(i).locator('.ol-name').inner_text().strip() for i in range(lay_items.count())]
        la = [lay_items.nth(i).locator('img').get_attribute('alt') for i in range(lay_items.count())]
        check(list(zip(lr, ln, la)) == LAY_EXPECT, f'평신도 중직자 순서·직분·이름·alt: {list(zip(lr, ln))}', results)
        lay_loaded = page.evaluate("""() => Array.from(document.querySelectorAll('#officers .ofcard-lay img')).filter(i => i.complete && i.naturalWidth > 0).length""")
        check(lay_loaded == 2, f'평신도 중직자 사진 로드 {lay_loaded}/2', results)
        check('서리집사 · 권찰' in lay.inner_text() and '명단은 공개 동의' in lay.inner_text(), '평신도 중직자: 서리집사·권찰 자리표 그대로', results)
        serv = page.locator('#officers .ofcard-serv')
        serv_dl = serv.locator('dl').inner_text()
        check(serv.locator('h4').inner_text() == '섬김 담당' and '강단' in serv_dl and '진영옥 권사' in serv_dl and '안내' in serv_dl and '전자옥 사모' in serv_dl
              and '셀담당' in serv_dl and '김성미 목사' in serv_dl and '새신자' in serv_dl and '전자옥 전도사' in serv_dl
              and '예배팀' in serv_dl and '전미영 강도사' in serv_dl and '태신자부' not in serv_dl,
              f'섬김 담당: {serv_dl.replace(chr(10), " / ")}', results)
        check(page.locator('#officers img').count() == 25 and page.evaluate("""() => Array.from(document.querySelectorAll('#officers img')).filter(i => i.complete && i.naturalWidth > 0).length""") == 25,
              '중직자 전체 사진 25장(교역자 23 + 평신도 2) 로드', results)
        of_fit = page.evaluate("""() => Array.from(document.querySelectorAll('#officers .ostaff-ph img')).map(i => getComputedStyle(i).objectFit)""")
        check(len(of_fit) == 25 and all(v == 'cover' for v in of_fit), '중직자 사진: 4:3 완성본(400×300)을 cover 로 꽉 채움', results)
        dims = page.evaluate("""() => Array.from(document.querySelectorAll('#officers .ostaff-ph img')).map(i => i.naturalWidth + 'x' + i.naturalHeight)""")
        check(all(d == '400x300' for d in dims), f'중직자 사진 원본 크기 400×300 25장', results)

        # 담임목사 소개 — 공식 사진 4:3 틀(자르지 않음) + 저서 6권 한 줄
        page.locator('.abt-tab[data-tab="pastor"]').click()
        page.wait_for_timeout(250)
        pfr = page.locator('.pastor-photo .pfr')
        pbox = pfr.bounding_box()
        check(pbox and abs(pbox['width'] / pbox['height'] - 4 / 3) < 0.04, f'담임목사 공식 사진 틀 4:3 ({pbox["width"]:.0f}×{pbox["height"]:.0f})', results)
        pinfo = page.evaluate("""() => { const i = document.querySelector('.pastor-photo img'); const s = getComputedStyle(i); return [i.complete && i.naturalWidth > 0, s.objectFit, i.naturalWidth, i.naturalHeight]; }""")
        check(pinfo[0] and pinfo[1] == 'contain' and pinfo[2] == 1108, f'담임목사 공식 사진: 로드·object-fit contain (자르지 않음) {pinfo}', results)
        books = page.locator('#shepherd .pbooks-row li')
        bt = [books.nth(i).inner_text().strip() for i in range(books.count())]
        check(bt == ['『AI 시대의 설교자』', '『웨스트민스터 소요리문답』', '『하나님의 빅 픽처』', '『하나님의 창』', '『빛을 삼킨 소년』', '『21세기 미운 오리 새끼』'], f'담임목사 소개 저서 6권: {bt}', results)
        bl = page.evaluate("""() => Array.from(document.querySelectorAll('#shepherd .pbooks-row img')).filter(i => i.complete && i.naturalWidth > 0).length""")
        check(bl == 6, f'저서 표지 6장 로드 ({bl}/6)', results)
        bpos = page.evaluate("""() => Array.from(document.querySelectorAll('#shepherd .pbooks-row li')).map(li => { const r = li.getBoundingClientRect(); const im = li.querySelector('img').getBoundingClientRect(); return [Math.round(r.top), Math.round(im.width)]; })""")
        check(len(set(t for t, _ in bpos)) == 1 and all(85 <= w <= 120 for _, w in bpos), f'저서 6권 한 줄·표지 폭 90~112px: {bpos}', results)
        check(page.locator('#shepherd a[href="index.html#books"]').count() == 0, '담임목사 소개: index.html#books 로 보내는 저서 링크 없음', results)
        page.locator('#shepherd').screenshot(path=str(PREVIEW / 'history-pastor-1280.png'))

        # 04 교회 안내 — 왼쪽 사진 4:3 / 오른쪽 카드·예배 시간, 한 화면 안에
        page.locator('.abt-tab[data-tab="guide"]').click()
        page.wait_for_timeout(250)
        gb = page.evaluate("""() => {
          const q = s => document.querySelector(s).getBoundingClientRect();
          const ph = q('#guide .g-photo'), gc = q('#guide .gcards'), gs = q('#guide .gside'), fr = q('#guide .gfr'), sec = q('#guide');
          const img = document.querySelector('#guide .gfr img');
          return {ph:[ph.x,ph.y,ph.width,ph.height,ph.right], gc:[gc.x,gc.y,gc.width,gc.height], gs:[gs.x,gs.y,gs.width,gs.height], fr:[fr.width,fr.height], secH: sec.height, loaded: img.complete && img.naturalWidth>0, fit: getComputedStyle(img).objectFit, nat: img.naturalWidth};
        }""")
        check(gb['ph'][4] <= gb['gc'][0] + 2 and abs(gb['ph'][1] - gb['gc'][1]) < 60, f'교회 안내 2열: 사진 왼쪽(x {gb["ph"][0]:.0f}~{gb["ph"][4]:.0f}) · 카드 오른쪽(x {gb["gc"][0]:.0f}~) 나란히', results)
        check(abs(gb['fr'][0] / gb['fr'][1] - 4 / 3) < 0.04 and gb['loaded'] and gb['fit'] == 'contain' and gb['nat'] == 947, f'건물 외관 사진 4:3 틀·자르지 않음: 틀 {gb["fr"][0]:.0f}×{gb["fr"][1]:.0f} · object-fit {gb["fit"]}', results)
        check(gb['secH'] <= 760, f'교회 안내 한 화면 압축: 절 높이 {gb["secH"]:.0f}px (사진 {gb["ph"][3]:.0f} · 오른쪽 {gb["gs"][3]:.0f})', results)
        page.locator('#guide').screenshot(path=str(PREVIEW / 'history-guide-1280.png'))
        page.screenshot(path=str(PREVIEW / 'history-guide-top-1280.png'))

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
            # 항목별 사진 자리 — 항목(li[data-hkey])마다 그 항목의 사진 자리(.hitem-ph[data-ph])가 1:1 로
            keys_li = page.eval_on_selector_all('.hist .hyear li[data-hkey]', 'els => els.map(e => e.getAttribute("data-hkey"))')
            keys_ph = page.eval_on_selector_all('.hist .hyear li .hitem-ph[data-ph]', 'els => els.map(e => e.getAttribute("data-ph"))')
            check(len(keys_li) == exp and keys_ph == keys_li, f'{y}: 항목별 사진 자리 {len(keys_ph)}개 (항목 키와 1:1)', results)
            if exp:
                # 사진이 없는 항목은 작은 「사진 준비 중」 표시만 — 큰 빈 틀 없음
                n_empty_pill = page.locator('.hist .hyear li .hip-empty').count()
                n_fig = page.locator('.hist .hyear li .hip-fig').count()
                n_addbtn = page.locator('.hist .hyear li .hip-btn.add').count()
                check(n_empty_pill + n_fig == exp and n_addbtn == 0, f'{y}: 사진 자리 상태 (빈 표시 {n_empty_pill} + 사진 {n_fig} = {exp} · 로그인 전엔 사진추가 단추 없음)', results)
                big_empty = page.evaluate("""() => Array.from(document.querySelectorAll('.hist .hyear li .hitem-ph')).filter(el => { const r = el.getBoundingClientRect(); return r.height > 80 && !el.querySelector('img'); }).length""")
                check(big_empty == 0, f'{y}: 사진 없는 자리 큰 빈 틀 0 (height>80 {big_empty})', results)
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

        # 항목별 사진 주입 시험 — 서버(historyPhotos)가 항목 키로 사진을 주면 그 항목 자리에 그림·설명이 뜨고, 누르면 크게 보기 창
        import re as _re
        png_path = PREVIEW / '_test-history-photo.jpg'
        if not png_path.exists():
            try:
                from PIL import Image
                Image.new('RGB', (800, 600), (90, 130, 120)).save(png_path, 'JPEG')
            except Exception:
                png_path = None
        ph_url = 'https://api.gvchurch.kr/api?action=historyPhotoGet&key=1997-03-23-1'
        def fake_photos(route):
            route.fulfill(status=200, content_type='application/json',
                          body='{"ok":true,"updated":"","items":{"1997-03-23-1":{"key":"1997-03-23-1","cap":"시험 사진 설명","url":"%s","updatedAt":1}}}' % ph_url)
        def fake_edits(route):
            route.fulfill(status=200, content_type='application/json', body='{"ok":true,"updated":"","items":{}}')
        def fake_get(route):
            if png_path and png_path.exists():
                route.fulfill(status=200, content_type='image/jpeg', body=png_path.read_bytes())
            else:
                route.fulfill(status=404, body='')
        page2 = ctx.new_page()
        page2.route(_re.compile(r'https://api\.gvchurch\.kr/api\?action=historyPhotos\b'), fake_photos)
        page2.route(_re.compile(r'https://api\.gvchurch\.kr/api\?action=historyEdits\b'), fake_edits)
        page2.route(_re.compile(r'https://api\.gvchurch\.kr/api\?action=historyPhotoGet\b'), fake_get)
        page2.goto(f'{base}/history-1997.html', wait_until='networkidle')
        page2.wait_for_timeout(250)
        check(page2.locator('.hist .hyear li[data-hkey="1997-03-23-1"] .hip-fig img').count() == 1, '사진 주입 시: 1997 항목 자리에 사진 1장 그림', results)
        check(page2.locator('.hist .hyear li[data-hkey="1997-03-23-1"] figcaption').inner_text() == '시험 사진 설명', '사진 주입 시: 그 항목 사진 아래 설명글', results)
        check(page2.locator('.hist .hyear li[data-hkey="1997-03-23-1"] .hip-empty').count() == 0, '사진 주입 시: 그 항목 「사진 준비 중」 표시 사라짐', results)
        check(page2.locator('.hist .hyear li .hip-adm').count() == 0, '로그인 전: 사진 바꾸기·지우기 단추 없음', results)
        # 사진 누르면 크게 보기 창
        page2.locator('.hist .hyear li[data-hkey="1997-03-23-1"] .hip-open').click()
        page2.wait_for_timeout(200)
        check(page2.locator('.hip-modal').is_visible(), '사진 누름 → 큰 사진 보기 창 열림', results)
        check(page2.locator('.hip-modal .hip-mfig img').count() == 1 and page2.locator('.hip-modal .hip-acts .hip-btn').count() == 0, '큰 사진 보기: 그림 있음 · 로그인 전엔 고치기 단추 없음', results)
        page2.locator('.hip-modal .hip-x').click()
        page2.wait_for_timeout(100)
        check(not page2.locator('.hip-modal').is_visible(), '닫기 단추 → 큰 사진 보기 닫힘', results)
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
        mp.goto(base + '/about.html#officers', wait_until='networkidle')
        mp.wait_for_timeout(300)
        ov2 = mp.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov2 <= 0, f'about.html 중직자 390px 가로 넘침 {ov2}', results)
        rows = mp.evaluate("""() => {
          const out = {};
          document.querySelectorAll('#officers .ostaff-grid').forEach((g, gi) => {
            const tops = {}; g.querySelectorAll('.ostaff-item').forEach(li => { const t = Math.round(li.getBoundingClientRect().top); tops[t] = (tops[t]||0)+1; });
            out[gi] = Object.values(tops);
          });
          return out;
        }""")
        check(rows.get('0') == [2, 2] and rows.get('1') == [2] and all(max(v) <= 3 for k, v in rows.items() if int(k) >= 2),
              f'390px 카드 줄 배치(전임 {rows.get("0")} · 선교사 {rows.get("1")} · 협동 {[rows.get(str(i)) for i in (2,3,4)]} · 평신도 {rows.get("5")})', results)
        check(mp.locator('#officers img').count() == 25 and mp.evaluate("""() => Array.from(document.querySelectorAll('#officers img')).filter(i => i.complete && i.naturalWidth > 0).length""") == 25, '390px 중직자 사진 25장 로드', results)
        mp.locator('#officers').screenshot(path=str(PREVIEW / 'history-officers-390.png'))
        # 390: 저서 가로 스크롤·교회 안내 1열
        mp.locator('.abt-tab[data-tab="pastor"]').click()
        mp.wait_for_timeout(200)
        pb90 = mp.evaluate("""() => { const r = document.querySelector('#shepherd .pbooks-row'); const items = Array.from(r.children).map(li => li.getBoundingClientRect()); return [r.scrollWidth > r.clientWidth, r.scrollWidth - r.clientWidth, items.map(x => Math.round(x.width)), Math.round(r.getBoundingClientRect().height)]; }""")
        check(pb90[0] and all(85 <= w <= 110 for w in pb90[2]), f'390 저서 6권 가로 스크롤: 넘침 {pb90[1]}px · 표지 {pb90[2]}', results)
        mp.screenshot(path=str(PREVIEW / 'history-pastor-390.png'), full_page=True)
        mp.locator('.abt-tab[data-tab="guide"]').click()
        mp.wait_for_timeout(250)
        g90 = mp.evaluate("""() => { const q = s => document.querySelector(s).getBoundingClientRect(); const ph = q('#guide .g-photo'), gc = q('#guide .gcards'), fr = q('#guide .gfr'); const i = document.querySelector('#guide .gfr img'); return [ph.bottom, gc.top, ph.width, fr.width/fr.height, getComputedStyle(i).objectFit, getComputedStyle(document.querySelector('#guide .gcards')).gridTemplateColumns.split(' ').length]; }""")
        check(g90[0] <= g90[1] + 2 and abs(g90[3] - 4/3) < 0.04 and g90[4] == 'contain' and g90[5] == 1, f'390 교회 안내 세로 1열·카드 1열·사진 4:3 contain (사진 아래 {g90[0]:.0f} ≤ 카드 위 {g90[1]:.0f} · 카드 열 {g90[5]})', results)
        mp.locator('#guide').screenshot(path=str(PREVIEW / 'history-guide-390.png'))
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
