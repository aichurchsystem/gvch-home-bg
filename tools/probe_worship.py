#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""worship.html 「이번 주 예배와 설교 본문」·주일예배 순서 확인 (로컬).
LD_LIBRARY_PATH=/workspace/.tools/chromelibs/root/usr/lib/x86_64-linux-gnu python3 tools/probe_worship.py
"""
import os, sys, time, socket, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, 'preview')


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=SITE,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    url = f'http://127.0.0.1:{port}/worship.html'
    os.makedirs(OUT, exist_ok=True)
    from playwright.sync_api import sync_playwright
    res = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--no-sandbox'])
            ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
            pg.goto(url, wait_until='networkidle'); pg.wait_for_timeout(600)
            res['wkbar'] = pg.inner_text('#wkRange')
            res['wklist'] = pg.inner_text('#wkList')[:600]
            res['week_days'] = pg.locator('#wkList .wkd').count()
            res['order_head'] = pg.inner_text('#order .pblock-head p')
            res['has_order_grid'] = pg.locator('#order .ogrid .ocol').count()
            pg.evaluate("document.getElementById('order').scrollIntoView()"); pg.wait_for_timeout(2500)
            res['order_head_after'] = pg.inner_text('#order .pblock-head p')
            res['order_note_after'] = pg.inner_text('#order .order-note')
            res['order_cols'] = pg.locator('#order .ogrid .ocol').count()
            res['order_txt'] = pg.inner_text('#order .ogrid')[:200]
            pg.screenshot(path=os.path.join(OUT, 'worship-2027-week-1280.png'), full_page=True)
            # 폰
            ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
            pg2 = ctx2.new_page(); pg2.goto(url, wait_until='networkidle'); pg2.wait_for_timeout(600)
            pg2.evaluate("document.getElementById('week').scrollIntoView()"); pg2.wait_for_timeout(400)
            pg2.screenshot(path=os.path.join(OUT, 'worship-2027-week-390.png'), full_page=False)
            res['m_overflow'] = pg2.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            res['errors'] = errs[:5]
            b.close()
    finally:
        srv.terminate()
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
