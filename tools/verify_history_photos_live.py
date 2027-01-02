#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 연혁 항목별 사진 · 글 고치기 — 라이브(gvchurch.kr) 실확인 (2027-01-02)

    LD_LIBRARY_PATH=/workspace/.syslib/usr/lib/x86_64-linux-gnu python3 tools/verify_history_photos_live.py

- 라이브 공개 페이지 · 관리자 화면(마스터키 Church0515 로그인) · Worker(api.gvchurch.kr) 실제 확인.
- 2005년 두 항목에 시험 사진을 올렸다가 **지워 끝 상태를 비운다**(historyPhotos·historyEdits 0건).
- 글 고치기 시험도 저장 → 연혁 페이지 반영 확인 → 「원래 글로 되돌리기」로 끝 상태 원상.
- 미리보기: preview/live-history-photos-*.png
"""
import json
import pathlib
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
from verify_history_pages import PREVIEW  # noqa: E402
from verify_history_photos_local import make_photos  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = 'https://gvchurch.kr'
API = 'https://api.gvchurch.kr/api'
SHOT = 'live-history-photos'


UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def api(action):
    req = urllib.request.Request(f'{API}?action={action}', headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8'))


def main():
    results = []
    def check(cond, msg):
        results.append(('PASS' if cond else 'FAIL', msg))
        return cond

    ping = api('ping')
    check(ping.get('ok') and ping.get('v') == '2027-01-02i', f"Worker ping v={ping.get('v')}")
    photos = make_photos()
    errors, bad = [], []

    def wire(pg, tag):
        pg.on('console', lambda m: errors.append(f'[{tag}] {m.text}') if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(f'[{tag}] {e}'))
        pg.on('response', lambda r: bad.append(f'[{tag}] {r.status} {r.url}') if r.status >= 400 else None)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ---------- 1. 공개(로그인 전) — 사진 없음 ----------
        pub = browser.new_context(viewport={'width': 1280, 'height': 900})
        pp = pub.new_page()
        wire(pp, 'pub0')
        pp.goto(BASE + '/history-2005.html', wait_until='networkidle')
        pp.wait_for_timeout(500)
        check(pp.locator('.hist .hyear li').count() == 2 and pp.locator('.hist .hyear li .hitem-ph[data-ph]').count() == 2,
              '라이브 history-2005: 항목 2 · 항목별 사진 자리 2')
        check(pp.locator('.hist .hyear li .hip-empty').count() == 2 and pp.locator('.hist .hyear li .hip-fig').count() == 0,
              '라이브 공개(사진 없음): 작은 「사진 준비 중」 2 · 그림 0')
        check(pp.locator('.hist-admnote').count() == 0 and pp.locator('.hip-btn').count() == 0, '라이브 공개: 관리 단추 없음')
        pp.screenshot(path=str(PREVIEW / f'{SHOT}-public-empty-1280.png'), full_page=True)

        # ---------- 2. 관리자 로그인 (마스터키 Church0515) ----------
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        page = ctx.new_page()
        wire(page, 'admin')
        page.goto(BASE + '/admin.html', wait_until='networkidle')
        page.fill('#admKey', 'Church0515')
        page.click('#admGo')
        page.wait_for_selector('#admApp', state='visible', timeout=25000)
        page.wait_for_timeout(700)
        check(page.locator('#atabHistoryBtn').is_visible(), '라이브 admin.html: 마스터 로그인 → 「교회 연혁」 탭 보임')
        page.click('#atabHistoryBtn')
        page.wait_for_selector('#hsYears .uupg-chip', timeout=20000)
        page.wait_for_timeout(500)
        check(page.locator('#hsYears .uupg-chip').count() == 22, f"연도 칩 {page.locator('#hsYears .uupg-chip').count()}개")
        page.locator('#hsYears .uupg-chip[data-hy="2005"]').click()
        page.wait_for_timeout(250)
        check(page.locator('#hsList .hs-item').count() == 2 and page.locator('#hsList .hs-noph').count() == 2, '2005년: 항목 2건 · 사진 없음 2')
        page.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-head').click()
        page.wait_for_timeout(300)
        check(page.locator('.hs-edit').is_visible() and page.input_value('#hsTitle') == '박재용 목사 안수', '항목 클릭 → 편집 칸 · 제목 그대로')
        page.set_input_files('[data-hsfile="2005-04-11-1"]', photos['a.jpg'])
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('사진을 올렸습니다') >= 0", timeout=30000)
        page.wait_for_function("(() => { const i = document.querySelector('.hs-pv'); return i && i.complete && i.naturalWidth > 0; })()", timeout=20000)
        page.wait_for_timeout(200)
        nat = page.evaluate("""() => { const i = document.querySelector('.hs-pv'); return i ? [i.complete, i.naturalWidth, i.naturalHeight] : null; }""")
        check(nat and nat[0] and nat[1] == 1200 and nat[2] == 900, f'라이브: 항목 2005-04-11-1에 사진 올림 {nat}')
        page.fill('#hsTitle', '박재용 목사 안수 (라이브 확인용 임시 제목)')
        page.fill('#hsDesc', '라이브 확인용 임시 설명 — 곧 되돌립니다')
        page.click('[data-hssave="2005-04-11-1"]')
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('저장했습니다') >= 0", timeout=20000)
        page.wait_for_timeout(300)
        stp = api('historyPhotos')
        ste = api('historyEdits')
        check(stp.get('ok') and list(stp.get('items', {}).keys()) == ['2005-04-11-1'], f"라이브 서버 historyPhotos: {list((stp.get('items') or {}).keys())}")
        check(ste.get('ok') and ste.get('items', {}).get('2005-04-11-1', {}).get('title') == '박재용 목사 안수 (라이브 확인용 임시 제목)',
              '라이브 서버 historyEdits: 고친 글 1건')
        page.screenshot(path=str(PREVIEW / f'{SHOT}-admin-2005-1280.png'), full_page=True)

        # ---------- 3. 라이브 연혁 페이지 — 마스터로 (같은 창 localStorage 유지) ----------
        mp = ctx.new_page()
        wire(mp, 'master')
        mp.goto(BASE + '/history-2005.html', wait_until='networkidle')
        mp.wait_for_timeout(600)
        mp.wait_for_function("(() => { const i = document.querySelector('li[data-hkey=\"2005-04-11-1\"] .hip-fig img'); return i && i.complete && i.naturalWidth > 0; })()", timeout=20000)
        check(mp.locator('.hist-admnote').is_visible(), '라이브 마스터: 관리자 안내 띠')
        check(mp.locator('.hist .hyear li .hip-fig').count() == 1 and mp.locator('li[data-hkey="2005-04-11-1"] .hip-fig img').count() == 1
              and mp.locator('li[data-hkey="2005-05-01-1"] .hip-btn.add').count() == 1,
              '라이브: 사진 있는 항목(2005-04-11-1)만 그림 · 다른 항목은 「＋ 사진 추가」')
        im = mp.evaluate("""() => { const i = document.querySelector('li[data-hkey="2005-04-11-1"] .hip-fig img'); return [i.complete, i.naturalWidth, i.naturalHeight]; }""")
        check(im[0] and im[1] == 1200, f'라이브 사진 로드 {im}')
        check('라이브 확인용 임시 제목' in mp.locator('li[data-hkey="2005-04-11-1"] strong').inner_text()
              and mp.locator('li[data-hkey="2005-04-11-1"] > p').inner_text() == '라이브 확인용 임시 설명 — 곧 되돌립니다',
              '라이브 연혁 페이지: 고친 제목·내용 글 반영')
        check(mp.locator('li[data-hkey="2005-04-11-1"] .hip-adm .hip-btn').count() == 2 and mp.locator('li[data-hkey="2005-05-01-1"] .hip-btn.add').count() == 1,
              '라이브 마스터: 사진 있는 항목 「바꾸기·지우기」 · 빈 항목 「＋ 사진 추가」')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-2005-1280.png'), full_page=True)
        mp.locator('li[data-hkey="2005-04-11-1"] .hip-open').click()
        mp.wait_for_timeout(350)
        check(mp.locator('.hip-modal').is_visible() and mp.locator('.hip-modal .hip-mfig img').count() == 1, '라이브: 항목 사진 누름 → 큰 사진 창')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-modal-1280.png'))
        mp.locator('.hip-modal .hip-x').click()
        mp.wait_for_timeout(200)

        # ---------- 4. 공개(로그인 전)로 라이브 연혁 페이지 ----------
        pub2 = browser.new_context(viewport={'width': 1280, 'height': 900})
        p2 = pub2.new_page()
        wire(p2, 'pub')
        p2.goto(BASE + '/history-2005.html', wait_until='networkidle')
        p2.wait_for_timeout(500)
        p2.wait_for_function("(() => { const i = document.querySelector('li[data-hkey=\"2005-04-11-1\"] .hip-fig img'); return !i || (i.complete && i.naturalWidth > 0); })()", timeout=20000)
        check(p2.locator('.hist .hyear li .hip-fig').count() == 1 and p2.locator('.hip-adm').count() == 0 and p2.locator('.hist-admnote').count() == 0,
              '라이브 공개: 사진 1장 보임 · 관리 단추 없음')
        p2.locator('li[data-hkey="2005-04-11-1"] .hip-open').click()
        p2.wait_for_timeout(300)
        check(p2.locator('.hip-modal').is_visible() and p2.locator('.hip-modal .hip-acts .hip-btn').count() == 0 and p2.locator('#hipMCap').count() == 0,
              '라이브 공개 큰 사진 창: 사진만 · 관리 단추 없음')
        p2.keyboard.press('Escape')
        p2.wait_for_timeout(150)
        p2.screenshot(path=str(PREVIEW / f'{SHOT}-public-2005-1280.png'), full_page=True)

        # about.html 전체 연혁표에도 반영
        p2.goto(BASE + '/about.html#history', wait_until='networkidle')
        p2.wait_for_timeout(700)
        t05 = p2.locator('#history .hyear#y2005').inner_text()
        check('라이브 확인용 임시 제목' in t05 and '라이브 확인용 임시 설명' in t05, '라이브 about.html 전체 연혁표에도 고친 글 반영')

        # ---------- 5. 390 ----------
        ctx390 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        p390 = ctx390.new_page()
        wire(p390, '390')
        p390.goto(BASE + '/admin.html', wait_until='networkidle')
        p390.fill('#admKey', 'Church0515')
        p390.click('#admGo')
        p390.wait_for_selector('#admApp', state='visible', timeout=25000)
        p390.wait_for_timeout(600)
        p390.click('#atabHistoryBtn')
        p390.wait_for_selector('#hsYears .uupg-chip', timeout=20000)
        p390.locator('#hsYears .uupg-chip[data-hy="2005"]').click()
        p390.wait_for_timeout(250)
        p390.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-head').click()
        p390.wait_for_timeout(400)
        ov = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov <= 0, f'라이브 390 관리자 교회 연혁 탭 넘침 {ov}')
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-admin-390.png'), full_page=True)
        p390.goto(BASE + '/history-2005.html', wait_until='networkidle')
        p390.wait_for_timeout(600)
        p390.wait_for_function("(() => { const i = document.querySelector('li[data-hkey=\"2005-04-11-1\"] .hip-fig img'); return i && i.complete && i.naturalWidth > 0; })()", timeout=20000)
        ov2 = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov2 <= 0, f'라이브 390 마스터 연혁 페이지 넘침 {ov2}')
        p390.locator('li[data-hkey="2005-04-11-1"] .hip-open').click()
        p390.wait_for_timeout(350)
        ov3 = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(p390.locator('.hip-modal').is_visible() and ov3 <= 0, f'라이브 390 큰 사진 창 · 넘침 {ov3}')
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-master-modal-390.png'))
        p390.locator('.hip-modal .hip-x').click()
        p390.wait_for_timeout(200)
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-master-2005-390.png'), full_page=True)

        pub390 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        q390 = pub390.new_page()
        wire(q390, 'pub390')
        q390.goto(BASE + '/history-2005.html', wait_until='networkidle')
        q390.wait_for_timeout(600)
        ov4 = q390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov4 <= 0, f'라이브 390 공개 연혁 페이지 넘침 {ov4}')
        q390.screenshot(path=str(PREVIEW / f'{SHOT}-public-2005-390.png'), full_page=True)

        # ---------- 6. 뒷정리 — 사진 지우기 · 글 되돌리기 (관리자 창) ----------
        page.wait_for_timeout(200)
        page.once('dialog', lambda d: d.accept())
        page.locator('#hsList .hs-item[data-hkey="2005-04-11-1"] .hs-head').click() if page.locator('.hs-edit').count() == 0 else None
        page.wait_for_timeout(300)
        page.locator('[data-hsdel="2005-04-11-1"]').click()
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('사진을 지웠습니다') >= 0", timeout=20000)
        page.wait_for_timeout(300)
        rs = page.locator('[data-hsreset="2005-04-11-1"]')
        check(rs.count() == 1, '뒷정리: 「원래 글로 되돌리기」 단추 있음')
        page.once('dialog', lambda d: d.accept())
        rs.click()
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('원래 글로 되돌렸습니다') >= 0", timeout=20000)
        page.wait_for_timeout(300)
        stp2 = api('historyPhotos')
        ste2 = api('historyEdits')
        check(stp2.get('ok') and stp2.get('items') == {}, f"뒷정리: 라이브 historyPhotos 0건 ({stp2.get('items')})")
        check(ste2.get('ok') and ste2.get('items') == {}, f"뒷정리: 라이브 historyEdits 0건 ({ste2.get('items')})")

        # 공개 페이지 끝 상태 — 작은 「사진 준비 중」 2 · 원래 제목
        p3 = pub2.new_page()
        wire(p3, 'pub-final')
        p3.goto(BASE + '/history-2005.html', wait_until='networkidle')
        p3.wait_for_timeout(600)
        check(p3.locator('.hist .hyear li .hip-empty').count() == 2 and p3.locator('.hip-fig').count() == 0, '끝 상태(공개): 빈 자리 작은 표시 2 · 사진 0')
        check(p3.locator('li[data-hkey="2005-04-11-1"] strong').inner_text() == '박재용 목사 안수'
              and p3.locator('li[data-hkey="2005-04-11-1"] > p').count() == 0, '끝 상태(공개): 원래 제목·내용 글로 돌아옴')
        p3.screenshot(path=str(PREVIEW / f'{SHOT}-final-public-2005-1280.png'), full_page=True)

        browser.close()

    check(not errors, f'콘솔 오류 0 (오류 {len(errors)}: {errors[:3]})')
    check(not bad, f'요청 실패(4xx/5xx) 0 (실패 {len(bad)}: {bad[:3]})')

    fails = [m for s, m in results if s == 'FAIL']
    for s, m in results:
        if s == 'FAIL':
            print(s, m)
    if '--verbose' in sys.argv:
        for s, m in results:
            print(s, m)
    print(f'{"PASS" if not fails else "FAIL"} — {len(results) - len(fails)}/{len(results)} 통과 (라이브 {BASE})')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
