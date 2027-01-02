#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""board.html 「예배 담당」 탭 수요예배 표 확인 (로컬, 로그인 세션을 심어서).
LD_LIBRARY_PATH=/workspace/.tools/chromelibs/root/usr/lib/x86_64-linux-gnu python3 tools/probe_wed.py
"""
import os, sys, time, socket, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, 'preview')
SESS = json.dumps({'name': '박재용 목사', 'office': '목사'})


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=SITE,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    url = f'http://127.0.0.1:{port}/board.html#worship'
    os.makedirs(OUT, exist_ok=True)
    from playwright.sync_api import sync_playwright
    res = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--no-sandbox'])
            ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
            ctx.add_init_script("try{localStorage.setItem('gvch_session_v1', %s);}catch(e){}" % json.dumps(SESS))
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
            pg.goto(url, wait_until='domcontentloaded')
            pg.wait_for_selector('#wpWrap table', timeout=25000)
            pg.wait_for_timeout(1500)

            def snap(label):
                d = pg.evaluate("""() => {
                  const box = document.querySelector('#wpWrap');
                  const hs = [...box.querySelectorAll('h3.wp-sub')].map(h => h.textContent);
                  const tbls = [...box.querySelectorAll('table.wp-table')];
                  const wed = box.querySelector('table.wp-wed');
                  return {
                    month: (document.querySelector('#wpMonth') || {}).textContent,
                    subs: hs,
                    tables: tbls.length,
                    wedRows: wed ? [...wed.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(c => c.innerText.replace(/\\n/g, ' '))) : null,
                    wedHead: wed ? [...wed.querySelectorAll('thead th')].map(c => c.innerText) : null,
                    sub: wed ? (wed.previousElementSibling || {}).textContent : null
                  };
                }""")
                res[label] = d

            snap('jan')
            pg.evaluate("document.querySelector('table.wp-wed') && document.querySelector('table.wp-wed').closest('.wp-wrap').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(OUT, 'board-wed-jan-1280.png'), full_page=True)

            # scroll the wed table into view and element-shot
            el = pg.query_selector('table.wp-wed')
            if el:
                el.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
                res['wed_jump'] = pg.evaluate("window.__el = document.querySelector('h3.wp-sub:last-of-type').textContent")

            # 2월
            pg.click('#wpNext'); pg.wait_for_timeout(400); snap('feb')
            # 9월(휴무 2주)
            for _ in range(7):
                pg.click('#wpNext'); pg.wait_for_timeout(150)
            snap('sep')
            # 11월(미정)
            pg.click('#wpNext'); pg.wait_for_timeout(150); pg.click('#wpNext'); pg.wait_for_timeout(300); snap('nov')
            # 12월
            pg.click('#wpNext'); pg.wait_for_timeout(300); snap('dec')
            # 다음 해 1월 (2028) — 표가 없어야
            pg.click('#wpNext'); pg.wait_for_timeout(300); snap('2028jan')
            # 이전 해 12월 (2026-12) 로는 못 감(2 clicks? from 2028-01 back 13)
            for _ in range(13):
                pg.click('#wpPrev'); pg.wait_for_timeout(100)
            snap('2026dec')
            res['errors'] = errs[:8]

            # 폰 390
            ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
            ctx2.add_init_script("try{localStorage.setItem('gvch_session_v1', %s);}catch(e){}" % json.dumps(SESS))
            pg2 = ctx2.new_page()
            pg2.goto(url, wait_until='domcontentloaded')
            pg2.wait_for_selector('#wpWrap table', timeout=25000)
            pg2.wait_for_timeout(1200)
            pg2.evaluate("document.querySelector('h3.wp-sub.wp-wed-sub, table.wp-wed') && document.querySelector('table.wp-wed').closest('.wp-wrap').scrollIntoView({block:'center'})")
            pg2.wait_for_timeout(300)
            pg2.screenshot(path=os.path.join(OUT, 'board-wed-jan-390.png'), full_page=False)
            # element shot of the section
            sec = pg2.query_selector('#btabWorship')
            res['m_overflow'] = pg2.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            res['m_wedwrap_overflow'] = pg2.evaluate("(() => { const w = document.querySelector('table.wp-wed'); if(!w) return null; const wr = w.closest('.wp-wrap'); return wr.scrollWidth - wr.clientWidth; })()")
            res['m_wedboxw'] = pg2.evaluate("(() => { const w = document.querySelector('table.wp-wed'); if(!w) return null; const r = w.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })()")
            # full-page shot for phone scrolled to the worship panel
            pg2.evaluate("document.querySelector('#wpMonth').scrollIntoView({block:'start'})")
            pg2.wait_for_timeout(300)
            pg2.screenshot(path=os.path.join(OUT, 'board-wed-jan-390-top.png'), full_page=False)
            b.close()
    finally:
        srv.terminate()
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
