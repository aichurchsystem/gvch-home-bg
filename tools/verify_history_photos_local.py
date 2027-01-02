#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 연혁 항목별 사진 · 글 고치기 — 로컬 전 구간 시험 (사이트 + Worker 로컬 서버)

    cd work/gvch-home-gvch... 아니고 work/gvch-home-bg
    LD_LIBRARY_PATH=/workspace/.syslib/usr/lib/x86_64-linux-gnu python3 tools/verify_history_photos_local.py

- 사이트: work/gvch-home-bg 를 임시 HTTP 서버로 (verify_history_pages.start_local 재사용)
- Worker: work/gvch-home-api-worker/tools/serve_local.mjs (node:sqlite 메모리 D1 · 실제 src/api.mjs)
  브라우저의 https://api.gvchurch.kr/api 요청을 이 로컬 서버로 돌려(init script) 진짜 로그인(마스터키 Church0515)·
  진짜 historyPhotos/historyPhotoSave/historyEdits API 로 시험한다. 운영 D1 은 건드리지 않는다.
- 확인: 빈 항목 작은 표시 · 사진 추가(진행률) · 바꾸기 · 지우기 · 설명 · 글 고치기 → 연혁 페이지 반영 ·
  큰 사진 보기 · 로그인 전엔 관리 단추 없음 · 390 넘침 0 · 콘솔 오류 0 · 미리보기 스크린샷(preview/)
"""
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request
import json

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
from verify_history_pages import start_local, PREVIEW, YEARS, EMPTY_YEARS, expected_counts  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

NODE = '/workspace/.tools/node/bin/node'
WORKER = HERE.parent / 'gvch-home-api-worker'
SHOT = 'history-photos'
TESTDIR = PREVIEW / '_hist-test'


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def make_photos():
    from PIL import Image, ImageDraw
    TESTDIR.mkdir(parents=True, exist_ok=True)
    out = {}
    specs = {
        'a.jpg': ((1200, 900), (196, 132, 70), '안수식 시험 사진 A'),
        'b.jpg': ((1400, 1050), (38, 110, 112), '기도처 설립 시험 사진 B'),
        'c.jpg': ((900, 1200), (110, 60, 120), '바꿔 올린 세로 사진 C'),
    }
    for name, (size, color, label) in specs.items():
        p = TESTDIR / name
        im = Image.new('RGB', size, color)
        d = ImageDraw.Draw(im)
        d.rectangle([40, 40, size[0] - 40, size[1] - 40], outline=(255, 255, 255), width=8)
        d.text((size[0] // 2 - 110, size[1] // 2 - 10), label, fill=(255, 255, 255))
        im.save(p, 'JPEG', quality=88)
        out[name] = str(p)
    return out


def main():
    srv, base = start_local()
    port = free_port()
    proc = subprocess.Popen([NODE, str(WORKER / 'tools' / 'serve_local.mjs'), str(port)],
                            cwd=str(WORKER), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    line = ''
    for _ in range(10):
        ln = proc.stdout.readline().strip()
        line += ln + '\n'
        if 'LISTENING' in ln:
            break
    if 'LISTENING' not in line:
        print('worker local server failed:', line)
        srv.shutdown()
        return 1
    api_base = f'http://127.0.0.1:{port}/api'
    photos = make_photos()
    results = []

    def check(cond, msg):
        results.append(('PASS' if cond else 'FAIL', msg))
        return cond

    REWRITE = """
    (function(){
      var LIVE = 'https://api.gvchurch.kr/api', LOCAL = %s;
      try {
        var of = window.fetch;
        window.fetch = function(u, o){
          if (typeof u === 'string' && u.indexOf(LIVE) === 0) u = LOCAL + u.slice(LIVE.length - 4);
          return of.call(this, u, o);
        };
        var oo = XMLHttpRequest.prototype.open;
        XMLHttpRequest.prototype.open = function(m, u){
          if (typeof u === 'string' && u.indexOf(LIVE) === 0) u = LOCAL + u.slice(LIVE.length - 4);
          return oo.apply(this, arguments);
        };
      } catch(e) {}
    })();
    """ % json.dumps(api_base)

    def api_state(action):
        with urllib.request.urlopen(f'{api_base}?action={action}', timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))

    errors, bad = [], []

    def wire(pg, tag):
        pg.on('console', lambda m: errors.append(f'[{tag}] {m.text}') if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(f'[{tag}] {e}'))
        pg.on('response', lambda r: bad.append(f'[{tag}] {r.status} {r.url}') if r.status >= 400 else None)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ============ 1. 로그인 전 (공개) — 사진 없음 ============
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        ctx.add_init_script(REWRITE)
        page = ctx.new_page()
        wire(page, 'pub-empty')
        page.goto(base + '/history-2005.html', wait_until='networkidle')
        page.wait_for_timeout(350)
        check(page.locator('.hist .hyear li').count() == 2, '2005 페이지: 항목 2건')
        check(page.locator('.hist .hyear li .hip-empty').count() == 2, '사진 없는 항목 2건: 작은 「사진 준비 중」 표시')
        check(page.locator('.hist .hyear li .hip-fig').count() == 0, '사진 없음: 그림 자리 없음')
        check(page.locator('.hist .hyear li[data-hkey]').count() == 2 and
              page.eval_on_selector_all('.hist .hyear li[data-hkey]', 'e=>e.map(x=>x.getAttribute("data-hkey"))') == ['2005-04-11-1', '2005-05-01-1'],
              '항목 키: 2005-04-11-1 · 2005-05-01-1 (항목마다 따로)')
        big_empty = page.evaluate("""() => Array.from(document.querySelectorAll('.hitem-ph')).filter(el => { const r = el.getBoundingClientRect(); return r.height > 80 && !el.querySelector('img'); }).length""")
        check(big_empty == 0, f'사진 없는 자리 큰 빈 틀 없음 (height>80: {big_empty})')
        check(page.locator('.hist-admnote').count() == 0 and page.locator('.hip-btn').count() == 0, '로그인 전: 관리자 안내·사진 추가 단추 없음')
        page.locator('li[data-hkey="2005-04-11-1"]').click()
        page.wait_for_timeout(200)
        check(page.locator('.hip-modal').count() == 0, '로그인 전: 빈 항목을 눌러도 창 없음')
        page.screenshot(path=str(PREVIEW / f'{SHOT}-public-empty-1280.png'), full_page=True)

        # ============ 2. 관리자 로그인 (마스터키 Church0515) ============
        page.goto(base + '/admin.html', wait_until='networkidle')
        page.fill('#admKey', 'Church0515')
        page.click('#admGo')
        page.wait_for_selector('#admApp', state='visible', timeout=20000)
        page.wait_for_timeout(600)
        check(page.locator('#atabHistoryBtn').is_visible(), 'admin.html: 마스터 로그인 → 「교회 연혁」 탭 보임')
        page.click('#atabHistoryBtn')
        page.wait_for_selector('#hsYears .uupg-chip', timeout=15000)
        page.wait_for_timeout(300)
        chips = page.locator('#hsYears .uupg-chip')
        check(chips.count() == 22, f'교회 연혁 탭: 연도 칩 {chips.count()}개')
        check(page.locator('#hsYears .uupg-chip.on').inner_text().startswith('2026'), '교회 연혁 탭: 기본 해 2026 (항목 있는 최근 해)')
        check(page.locator('#hsReload').is_visible(), '교회 연혁 탭: 「새로 고침」 단추 보임')
        page.locator('#hsYears .uupg-chip[data-hy="2005"]').click()
        page.wait_for_timeout(200)
        check(page.locator('#hsList .hs-item').count() == 2, '2005년: 항목 2건 목록')
        check(page.locator('#hsList .hs-noph').count() == 2, '2005년: 사진 없는 항목 「사진 없음」 표시')
        page.screenshot(path=str(PREVIEW / f'{SHOT}-admin-list-1280.png'), full_page=True)

        # 항목을 눌러 사진 올리기 (진행률 포함)
        page.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-head').click()
        page.wait_for_timeout(200)
        check(page.locator('.hs-edit').is_visible(), '항목 클릭 → 고치기 칸 열림')
        check(page.input_value('#hsDate') == '2005. 4. 11' and page.input_value('#hsTitle') == '박재용 목사 안수'
              and page.input_value('#hsCat') == '교역자', '편집 칸: 날짜·분류·제목 지금 글이 채워짐')
        check(page.locator('.hs-pv-empty').is_visible(), '사진 없는 항목: 「아직 사진이 없습니다」 자리')
        cdp = ctx.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 20,
                                                       'downloadThroughput': -1, 'uploadThroughput': 90 * 1024})
        page.set_input_files('[data-hsfile="2005-04-11-1"]', photos['a.jpg'])
        page.wait_for_timeout(350)
        prog_visible = page.locator('#hsProg').is_visible()
        pct_txt = page.locator('#hsPct').inner_text() if prog_visible else ''
        page.screenshot(path=str(PREVIEW / f'{SHOT}-admin-uploading-1280.png'), full_page=True)
        check(prog_visible, f'올리는 중: 진행률 막대 보임 (퍼센트 {pct_txt!r})')
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('사진을 올렸습니다') >= 0", timeout=25000)
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 0,
                                                       'downloadThroughput': -1, 'uploadThroughput': -1})
        page.wait_for_timeout(200)
        loaded = page.evaluate("""() => { const i = document.querySelector('.hs-pv'); return i ? [i.complete, i.naturalWidth, i.naturalHeight] : null; }""")
        check(loaded and loaded[0] and loaded[1] == 1200 and loaded[2] == 900, f'사진 올림 성공: 미리보기 1200×900 로드 {loaded}')
        check(page.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-thumb img').count() == 1, '목록 썸네일에도 사진')
        check(page.locator('#hsStatus').inner_text().find('사진을 올렸습니다') >= 0, '성공 문구 표시')

        # 글 고치기 저장
        page.fill('#hsTitle', '박재용 목사 안수 (안수식 사진)')
        page.fill('#hsDesc', '2005년 4월 11일 안수식 — 시험 사진 설명')
        page.click('[data-hssave="2005-04-11-1"]')
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('저장했습니다') >= 0", timeout=15000)
        page.wait_for_timeout(200)
        check(page.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-edited').count() == 1, '글 저장 → 「고침」 표시')
        check('안수식 사진' in page.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-info b').inner_text(), '목록 제목이 고친 글로')

        # 두 번째 항목: 사진 + 설명
        page.locator('.hs-item[data-hkey="2005-05-01-1"] .hs-head').click()
        page.wait_for_timeout(200)
        page.set_input_files('[data-hsfile="2005-05-01-1"]', photos['b.jpg'])
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('사진을 올렸습니다') >= 0", timeout=20000)
        page.wait_for_timeout(250)
        page.fill('#hsCapIn', '2005년 5월, 고덕동 기도처 설립 예배')
        page.click('[data-hscap="2005-05-01-1"]')
        page.wait_for_function("document.querySelector('#hsStatus').textContent.indexOf('사진 설명을 저장했습니다') >= 0", timeout=15000)
        page.wait_for_timeout(250)
        page.screenshot(path=str(PREVIEW / f'{SHOT}-admin-2005-1280.png'), full_page=True)
        check(page.locator('.hs-item[data-hkey="2005-05-01-1"] .hs-pv').count() == 1, '두 번째 항목에도 따로 사진')

        st = api_state('historyPhotos')
        check(st.get('ok') and len(st.get('items', {})) == 2 and st['items']['2005-04-11-1']['cap'] == ''
              and st['items']['2005-05-01-1']['cap'] == '2005년 5월, 고덕동 기도처 설립 예배',
              f'서버 historyPhotos: 항목 2건 · 각자 설명 ({(st.get("items") or {}).keys()})')
        st2 = api_state('historyEdits')
        check(st2.get('ok') and len(st2.get('items', {})) == 1 and st2['items']['2005-04-11-1']['title'] == '박재용 목사 안수 (안수식 사진)'
              and st2['items']['2005-04-11-1']['desc'] == '2005년 4월 11일 안수식 — 시험 사진 설명',
              '서버 historyEdits: 2005-04-11-1 고친 글 1건')

        # ============ 3. 관리자로 연혁 페이지 — 사진 자리 · 큰 보기 · 바꾸기 · 지우기 · 다시 추가 ============
        mp = ctx.new_page()
        wire(mp, 'master')
        mp.goto(base + '/history-2005.html', wait_until='networkidle')
        mp.wait_for_timeout(400)
        check(mp.locator('.hist-admnote').is_visible(), '마스터로 들어온 연혁 페이지: 관리자 안내 띠')
        check(mp.locator('.hist .hyear li .hip-fig').count() == 2, '항목 2건 모두 각자 사진 그림')
        imgs = mp.evaluate("""() => Array.from(document.querySelectorAll('.hist .hyear li .hip-fig img')).map(i => [i.complete, i.naturalWidth, i.naturalHeight])""")
        check(len(imgs) == 2 and all(i[0] and i[1] > 0 for i in imgs), f'사진 2장 로드 {imgs}')
        check('안수식 사진' in mp.locator('li[data-hkey="2005-04-11-1"] strong').inner_text()
              and mp.locator('li[data-hkey="2005-04-11-1"] > p').inner_text() == '2005년 4월 11일 안수식 — 시험 사진 설명',
              '연혁 페이지: 고친 제목·내용 글 반영')
        check(mp.locator('li[data-hkey="2005-05-01-1"] figure figcaption').inner_text() == '2005년 5월, 고덕동 기도처 설립 예배',
              '연혁 페이지: 사진 설명(caption) 반영')
        check(mp.locator('.hist .hyear li .hip-adm .hip-btn').count() == 4, '마스터: 항목마다 「사진 바꾸기 · 지우기」 단추 (2항목×2)')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-2005-1280.png'), full_page=True)

        mp.locator('li[data-hkey="2005-05-01-1"] .hip-open').click()
        mp.wait_for_timeout(250)
        check(mp.locator('.hip-modal').is_visible() and mp.locator('.hip-modal .hip-mfig img').count() == 1, '항목 사진 누름 → 큰 사진 보기 창')
        check(mp.input_value('#hipMCap') == '2005년 5월, 고덕동 기도처 설립 예배', '큰 사진 창: 사진 설명 칸에 지금 설명')
        check(mp.locator('.hip-modal [data-mact="pick"]').inner_text() == '사진 바꾸기' and mp.locator('.hip-modal [data-mact="del"]').count() == 1, '큰 사진 창(마스터): 바꾸기·지우기 단추')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-modal-1280.png'))
        mp.locator('.hip-modal .hip-x').click()
        mp.wait_for_timeout(150)
        check(not mp.locator('.hip-modal').is_visible(), '큰 사진 창 닫힘')

        # 「사진 바꾸기」 (항목 옆 단추) → 파일 고르기 → 세로 사진 C
        with mp.expect_file_chooser() as fc:
            mp.locator('li[data-hkey="2005-04-11-1"] .hip-adm [data-hact="change"]').click()
        fc.value.set_files(photos['c.jpg'])
        mp.wait_for_function("document.querySelector('#hipMMsg').textContent.indexOf('사진을 올렸습니다') >= 0", timeout=20000)
        mp.wait_for_timeout(300)
        nat = mp.evaluate("""() => { const i = document.querySelector('.hip-modal .hip-mfig img'); return i ? [i.complete, i.naturalWidth, i.naturalHeight] : null; }""")
        check(nat and nat[0] and nat[1] == 900 and nat[2] == 1200, f'사진 바꾸기: 900×1200 세로 사진으로 바뀜 {nat}')
        mp.locator('.hip-modal .hip-x').click()
        mp.wait_for_timeout(200)
        inline = mp.evaluate("""() => { const i = document.querySelector('li[data-hkey="2005-04-11-1"] .hip-fig img'); return [i.complete, i.naturalWidth, i.naturalHeight]; }""")
        check(inline[0] and inline[1] == 900 and inline[2] == 1200, f'항목 자리 사진도 바뀐 사진(캐시 갱신) {inline}')

        # 「지우기」 → 사진 자리 사라지고 「사진 추가」 단추
        mp.once('dialog', lambda d: d.accept())
        mp.locator('li[data-hkey="2005-05-01-1"] .hip-adm [data-hact="del"]').click()
        mp.wait_for_function("!document.querySelector('li[data-hkey=\"2005-05-01-1\"] .hip-fig') && document.querySelector('li[data-hkey=\"2005-05-01-1\"] .hip-btn.add')", timeout=15000)
        mp.wait_for_timeout(200)
        check(mp.locator('li[data-hkey="2005-05-01-1"] .hip-empty').count() == 0 and mp.locator('li[data-hkey="2005-05-01-1"] .hip-btn.add').count() == 1,
              '지우기 → 그 항목만 사진 사라지고 「＋ 사진 추가」 단추')
        check(mp.locator('li[data-hkey="2005-04-11-1"] .hip-fig').count() == 1, '지우기는 그 항목만 — 다른 항목 사진 그대로')

        # 항목(빈 자리)을 눌러 사진 추가 (마스터) → 창에서 「사진 고르기」
        mp.locator('li[data-hkey="2005-05-01-1"] strong').click()
        mp.wait_for_timeout(250)
        check(mp.locator('.hip-modal').is_visible() and mp.locator('.hip-noimg').is_visible(), '빈 항목을 누름 → 「사진 고르기」 창')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-add-modal-1280.png'))
        with mp.expect_file_chooser() as fc2:
            mp.locator('.hip-modal [data-mact="pick"]').click()
        fc2.value.set_files(photos['b.jpg'])
        mp.wait_for_function("document.querySelector('#hipMMsg').textContent.indexOf('사진을 올렸습니다') >= 0", timeout=20000)
        mp.wait_for_timeout(300)
        check(mp.locator('.hip-modal #hipMCap').is_visible(), '빈 항목에 사진 올림 → 큰 사진 창 + 설명 칸')
        mp.fill('#hipMCap', '다시 올린 기도처 설립 사진')
        mp.click('.hip-modal [data-mact="cap"]')
        mp.wait_for_function("document.querySelector('#hipMMsg').textContent.indexOf('설명을 저장했습니다') >= 0", timeout=15000)
        mp.wait_for_timeout(200)
        mp.locator('.hip-modal .hip-x').click()
        mp.wait_for_timeout(150)
        check(mp.locator('li[data-hkey="2005-05-01-1"] figure figcaption').inner_text() == '다시 올린 기도처 설립 사진', '다시 올린 사진 + 설명 저장 → 항목 자리 반영')
        mp.screenshot(path=str(PREVIEW / f'{SHOT}-master-2005-after-1280.png'), full_page=True)

        # ============ 4. 390 — 관리자 화면 · 연혁 페이지(마스터) ============
        ctx390 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        ctx390.add_init_script(REWRITE)
        p390 = ctx390.new_page()
        wire(p390, 'adm390')
        p390.goto(base + '/admin.html', wait_until='networkidle')
        p390.fill('#admKey', 'Church0515')
        p390.click('#admGo')
        p390.wait_for_selector('#admApp', state='visible', timeout=20000)
        p390.wait_for_timeout(500)
        p390.click('#atabHistoryBtn')
        p390.wait_for_selector('#hsYears .uupg-chip', timeout=15000)
        p390.locator('#hsYears .uupg-chip[data-hy="2005"]').click()
        p390.wait_for_timeout(200)
        p390.locator('.hs-item[data-hkey="2005-04-11-1"] .hs-head').click()
        p390.wait_for_timeout(300)
        ov = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov <= 0, f'390 관리자 교회 연혁 탭 가로 넘침 {ov}')
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-admin-390.png'), full_page=True)

        p390.goto(base + '/history-2005.html', wait_until='networkidle')
        p390.wait_for_timeout(400)
        ov2 = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov2 <= 0, f'390 마스터 연혁 페이지 가로 넘침 {ov2}')
        check(p390.locator('.hist .hyear li .hip-fig').count() == 2 and p390.locator('.hist-admnote').is_visible(), '390 마스터: 사진 2 · 관리자 띠')
        p390.locator('li[data-hkey="2005-04-11-1"] .hip-open').click()
        p390.wait_for_timeout(300)
        ov3 = p390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(p390.locator('.hip-modal').is_visible() and ov3 <= 0, f'390 큰 사진 보기 창 열림 · 넘침 {ov3}')
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-master-modal-390.png'))
        p390.locator('.hip-modal .hip-x').click()
        p390.wait_for_timeout(150)
        p390.screenshot(path=str(PREVIEW / f'{SHOT}-master-2005-390.png'), full_page=True)

        # ============ 5. 로그인 전 (공개) — 사진 보임 · 큰 보기 · 관리 단추 없음 ============
        pub = browser.new_context(viewport={'width': 1280, 'height': 900})
        pub.add_init_script(REWRITE)
        pp = pub.new_page()
        wire(pp, 'public')
        pp.goto(base + '/history-2005.html', wait_until='networkidle')
        pp.wait_for_timeout(400)
        check(pp.locator('.hist-admnote').count() == 0 and pp.locator('.hip-adm').count() == 0 and pp.locator('.hip-btn').count() == 0,
              '로그인 전: 관리자 안내·바꾸기·지우기·사진추가 단추 없음')
        check(pp.locator('.hist .hyear li .hip-fig').count() == 2, '로그인 전: 항목별 사진 2장 보임')
        check(pp.locator('li[data-hkey="2005-04-11-1"] strong').inner_text() == '박재용 목사 안수 (안수식 사진)', '로그인 전: 고친 제목 보임')
        check(pp.locator('li[data-hkey="2005-04-11-1"] > p').inner_text() == '2005년 4월 11일 안수식 — 시험 사진 설명', '로그인 전: 고친 내용 글 보임')
        pp.locator('li[data-hkey="2005-04-11-1"] .hip-open').click()
        pp.wait_for_timeout(250)
        check(pp.locator('.hip-modal').is_visible() and pp.locator('.hip-modal .hip-acts .hip-btn').count() == 0 and pp.locator('#hipMCap').count() == 0,
              '로그인 전 큰 사진 보기: 사진만 · 관리 단추·설명 칸 없음')
        pp.keyboard.press('Escape')
        pp.wait_for_timeout(150)
        check(not pp.locator('.hip-modal').is_visible(), 'Esc → 큰 사진 창 닫힘')
        pp.screenshot(path=str(PREVIEW / f'{SHOT}-public-2005-1280.png'), full_page=True)

        # about.html 전체 연혁표에도 고친 글이 반영되는지
        pp.goto(base + '/about.html#history', wait_until='networkidle')
        pp.wait_for_timeout(500)
        t05 = pp.locator('#history .hyear#y2005').inner_text()
        check('박재용 목사 안수 (안수식 사진)' in t05 and '2005년 4월 11일 안수식 — 시험 사진 설명' in t05, 'about.html 전체 연혁표에도 고친 제목·내용 반영')

        pub390 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pub390.add_init_script(REWRITE)
        q390 = pub390.new_page()
        wire(q390, 'pub390')
        q390.goto(base + '/history-2005.html', wait_until='networkidle')
        q390.wait_for_timeout(400)
        ov4 = q390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(ov4 <= 0, f'390 로그인 전 연혁 페이지 가로 넘침 {ov4}')
        q390.locator('li[data-hkey="2005-05-01-1"] .hip-open').click()
        q390.wait_for_timeout(300)
        ov5 = q390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        check(q390.locator('.hip-modal').is_visible() and ov5 <= 0, f'390 로그인 전 큰 사진 창 · 넘침 {ov5}')
        q390.screenshot(path=str(PREVIEW / f'{SHOT}-public-modal-390.png'))
        q390.locator('.hip-modal .hip-x').click()
        q390.wait_for_timeout(150)
        q390.screenshot(path=str(PREVIEW / f'{SHOT}-public-2005-390.png'), full_page=True)

        # 다른 해(2026) 페이지에도 항목별 자리 — 신창목 전도사 사임 항목 그대로
        pp.goto(base + '/history-2026.html', wait_until='networkidle')
        pp.wait_for_timeout(350)
        n26 = pp.locator('.hist .hyear li').count()
        check(pp.locator('.hist .hyear li .hitem-ph[data-ph]').count() == n26 and n26 > 0, f'2026 페이지: 항목 {n26}건 모두 각자 사진 자리')
        li26 = pp.locator('.hist .hyear li', has_text='신창목 전도사 사임')
        check(li26.count() == 1 and '2026. 12. 31' in li26.inner_text(), '2026 페이지: 「2026. 12. 31 신창목 전도사 사임」 항목 그대로')

        # 모든 해(22개) 페이지 — 항목 수 · 항목 키와 사진 자리 1:1
        counts = expected_counts()
        for y in YEARS:
            exp = 0 if y in EMPTY_YEARS else counts.get(y, 0)
            pp.goto(f'{base}/history-{y}.html', wait_until='networkidle')
            pp.wait_for_timeout(120)
            n = pp.locator('.hist .hyear li').count()
            keysli = pp.eval_on_selector_all('.hist .hyear li[data-hkey]', 'e=>e.map(x=>x.getAttribute("data-hkey"))')
            keysph = pp.eval_on_selector_all('.hist .hyear li .hitem-ph[data-ph]', 'e=>e.map(x=>x.getAttribute("data-ph"))')
            check(n == exp and keysph == keysli and len(keysph) == exp, f'{y} 페이지: 항목 {n}건 · 항목별 사진 자리 1:1 ({len(keysph)})')
        # 390 넘침 — 여러 해 표본
        for y in ('1997', '2010', '2026', '2027'):
            q390.goto(f'{base}/history-{y}.html', wait_until='networkidle')
            q390.wait_for_timeout(200)
            ovv = q390.evaluate('document.documentElement.scrollWidth - window.innerWidth')
            check(ovv <= 0, f'390 {y} 페이지 가로 넘침 {ovv}')

        browser.close()

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
    srv.shutdown()

    check(not errors, f'콘솔 오류 0 (오류 {len(errors)}: {errors[:3]})')
    check(not bad, f'요청 실패(4xx/5xx) 0 (실패 {len(bad)}: {bad[:3]})')

    fails = [m for s, m in results if s == 'FAIL']
    for s, m in results:
        if s == 'FAIL':
            print(s, m)
    if '--verbose' in sys.argv:
        for s, m in results:
            print(s, m)
    print(f'{"PASS" if not fails else "FAIL"} — {len(results) - len(fails)}/{len(results)} 통과')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
