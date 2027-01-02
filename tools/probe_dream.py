#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""꿈이있는 예배 3회 제목·본문 확인 — board.html 「예배 담당」 표 · 「담임목사 스케줄표」 예배별 보기 (로컬).

LD_LIBRARY_PATH=/workspace/.tools/chromelibs/root/usr/lib/x86_64-linux-gnu python3 tools/probe_dream.py
"""
import os, sys, time, socket, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, 'preview')
SESS = json.dumps({'name': '박재용 목사', 'office': '목사'})
PASS, FAIL = [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append((name, detail))
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)[:260]) if detail != '' else ''))


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=SITE,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    base = f'http://127.0.0.1:{port}/board.html'
    os.makedirs(OUT, exist_ok=True)
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--no-sandbox'])
            ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
            ctx.add_init_script("try{localStorage.setItem('gvch_session_v1', %s);}catch(e){}" % json.dumps(SESS))
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(base + '#worship', wait_until='domcontentloaded')
            pg.wait_for_selector('#wpWrap table', timeout=25000)
            pg.wait_for_timeout(1200)

            # ---- 「예배 담당」 꿈이있는 예배 표 (dream-plan.js) ----
            dream = pg.evaluate("""() => { const t = document.querySelector('#wpWrap table.wp-dream:not(.wp-wed)'); if(!t) return null;
                return {head: [...t.querySelectorAll('thead th')].map(x=>x.innerText), rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(c => c.innerText.replace(/\\n/g,' ').trim()))}; }""")
            check('예배 담당 — 「꿈이있는 예배」 표 있음 (설교자·제목·본문 열)', dream and dream['head'] == ['주일', '설교자', '제목', '본문'], dream and dream['head'])
            if dream:
                r0 = dream['rows'][0]; r3 = dream['rows'][3]; r1 = dream['rows'][1]
                check('1/3 — 박재용 목사 · 「새 일을 일으키시는 하나님」 · 이사야 43:18~21', all(k in ' '.join(r0) for k in ['1/3', '박재용 목사', '새 일을 일으키시는 하나님', '이사야 43:18~21']), r0)
                check('1/10 — 제목 빈 값 그대로 (—)', '—' in ' '.join(r1) and '김성미 목사' in ' '.join(r1), r1)
                check('1/24 — 박재용 목사 · 「와서 보라」 · 요한복음 1:43~51', all(k in ' '.join(r3) for k in ['1/24', '박재용 목사', '와서 보라', '요한복음 1:43~51']), r3)
            pg.locator('#wpWrap table.wp-dream:not(.wp-wed)').first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(OUT, 'board-dream-worship-1280.png'), full_page=False)
            pg.click('#wpNext'); pg.wait_for_timeout(500)
            dream_f = pg.evaluate("""() => { const t = document.querySelector('#wpWrap table.wp-dream:not(.wp-wed)'); if(!t) return null;
                return [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(c => c.innerText.replace(/\\n/g,' ').trim())); }""")
            check('2월 — 2/7 박재용 목사 · 「주의 영광을 보는 사람」 · 베드로후서 1:16~19', dream_f and all(k in ' '.join(dream_f[0]) for k in ['2/7', '박재용 목사', '주의 영광을 보는 사람', '베드로후서 1:16~19']), dream_f and dream_f[0])

            # ---- 「담임목사 스케줄표」 (schedule-2027.js + dream-plan.js) ----
            pg.click('#btabScheduleBtn'); pg.wait_for_selector('#scWrap table.sc-table', timeout=25000)
            pg.wait_for_timeout(700)
            pg.click('#scViews .sc-vchip[data-v="dream"]'); pg.wait_for_timeout(500)
            rows = pg.locator('#scWrap table tbody tr').all_inner_texts()
            check('스케줄표 꿈이있는 예배 1월 5줄', len(rows) == 5, len(rows))
            check('1/3 「새 일을 일으키시는 하나님」 이사야 43:18~21 · 담당 박재용 목사', all(k in rows[0] for k in ['새 일을 일으키시는 하나님', '이사야 43:18~21', '담당 박재용 목사']), rows[0].replace('\n', ' | ')[:200])
            check('1/10 미정 그대로 · 김성미 목사', '미정' in rows[1] and '김성미 목사' in rows[1], rows[1].replace('\n', ' | ')[:200])
            check('1/24 「와서 보라」 요한복음 1:43~51', all(k in rows[3] for k in ['와서 보라', '요한복음 1:43~51', '담당 박재용 목사']), rows[3].replace('\n', ' | ')[:200])
            check('1/31 「없음」 그대로', '없음' in rows[4], rows[4].replace('\n', ' | ')[:200])
            pg.evaluate("window.scrollTo(0, document.querySelector('#scViews').getBoundingClientRect().top + window.scrollY - 12)"); pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(OUT, 'board-dream-schedule-view-1280.png'))
            pg.click('#scMonths .uupg-chip[data-m="2"]'); pg.wait_for_timeout(500)
            rows2 = pg.locator('#scWrap table tbody tr').all_inner_texts()
            check('2월 — 2/7 「주의 영광을 보는 사람」 베드로후서 1:16~19', any(all(k in r for k in ['2.7', '주의 영광을 보는 사람', '베드로후서 1:16~19']) for r in rows2), [r.replace('\n', ' | ')[:120] for r in rows2])
            # 전체 보기에서도 꿈이있는 예배 제목·본문 보임
            pg.click('#scMonths .uupg-chip[data-m="1"]'); pg.wait_for_timeout(400)
            pg.click('#scViews .sc-vchip[data-v="all"]'); pg.wait_for_timeout(500)
            r3 = pg.locator('#scWrap table tbody tr').nth(2).inner_text()
            check('전체 보기 1/3 줄 — 꿈이있는예배 「새 일을 일으키시는 하나님」 이사야 43:18~21', ('새 일을 일으키시는 하나님' in r3) and ('이사야 43:18~21' in r3), r3.replace('\n', ' | ')[:260])
            r24 = pg.locator('#scWrap table tbody tr').nth(23).inner_text()
            check('전체 보기 1/24 줄 — 「와서 보라」 요한복음 1:43~51', ('와서 보라' in r24) and ('요한복음 1:43~51' in r24), r24.replace('\n', ' | ')[:260])

            # 스케줄 자료 자체 확인 (schedule-2027.js)
            w = pg.evaluate("""() => { const s = window.GVCH_SCHEDULE_2027; const f = d => (s.worship[d]||[]).filter(x => x.k==='꿈이있는예배')[0]; return [f('2027-01-03'), f('2027-01-24'), f('2027-02-07')]; }""")
            check('schedule-2027.js — 세 날짜 꿈이있는예배 t·s 들어 있음', all(x.get('t') and x.get('s') for x in w), w)
            errs = [e for e in errs if 'api.gvchurch.kr' not in e]
            check('JS 오류 0 (로컬 API 연결 오류 제외)', len(errs) == 0, errs[:2])
            b.close()
    finally:
        srv.terminate()
    print('==== 결과: PASS %d · FAIL %d ====' % (len(PASS), len(FAIL)))
    for n, d in FAIL:
        print('  FAIL:', n)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    sys.exit(main())
