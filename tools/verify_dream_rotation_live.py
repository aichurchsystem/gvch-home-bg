#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라이브 검증 — gvchurch.kr 꿈이있는 예배 담당 순환 재편성(2027-01-02) · 사임한 전도사 제거.

LD_LIBRARY_PATH=/workspace/.tools/chromelibs/root/usr/lib/x86_64-linux-gnu python3 work/gvch-home-bg/tools/verify_dream_rotation_live.py
"""
import os, sys, time, json, datetime, pathlib

SITE = 'https://gvchurch.kr'
OUT = pathlib.Path('/workspace/work/gvch-home-bg/preview'); OUT.mkdir(exist_ok=True)
PASS, FAIL = [], []
CUR = ['김성미 목사', '전미영 강도사', '전자옥 전도사', '박재용 목사']


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append((name, detail))
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)[:260]) if detail != '' else ''), flush=True)


def expected():
    out = {}
    d = datetime.date(2027, 3, 1)
    while d <= datetime.date(2027, 12, 31):
        if d.weekday() == 6:
            suns = [x for x in range(1, d.day + 1) if datetime.date(d.year, d.month, x).weekday() == 6]
            out[d.isoformat()] = CUR[len(suns) - 1] if len(suns) <= 4 else ''
        d += datetime.timedelta(days=1)
    return out


def main():
    from playwright.sync_api import sync_playwright
    EXP = expected()
    SESS = json.dumps({'name': '박재용 목사', 'office': '목사'})
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])

        # ---------- 1) board.html 「예배 담당」 탭 꿈이있는 예배 표 ----------
        ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
        ctx.add_init_script("try{localStorage.setItem('gvch_session_v1', %s);}catch(e){}" % json.dumps(SESS))
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(SITE + '/board.html?live=' + str(int(time.time())) + '#worship', wait_until='domcontentloaded')
        pg.wait_for_selector('#wpWrap table.wp-dream:not(.wp-wed)', timeout=30000)
        pg.wait_for_timeout(800)
        sub = pg.inner_text('#wpWrap h3.wp-sub')
        check('예배 담당 — 꿈이있는 예배 머리말이 새 순환(첫째~넷째 주 · 다섯째 주 없음)', '다섯째 주 없음' in sub and '김성미 목사' in sub, sub[:120])
        bad = []
        months = ['2027-%02d' % m for m in range(1, 13)]
        for i, ym in enumerate(months):
            if i > 0:
                pg.click('#wpNext'); pg.wait_for_timeout(500)
            rows = pg.evaluate("""() => { const t = document.querySelector('#wpWrap table.wp-dream:not(.wp-wed)'); return t ? [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(c => c.innerText.replace(/\\n/g,' ').trim())) : null; }""")
            if ym in ('2027-01', '2027-02'):
                continue
            for r in rows:
                head = r[0]  # '1주 · 3/7'
                md = head.split('·')[-1].strip()
                mm, dd = md.split('/')
                iso = '%s-%02d-%02d' % (ym[:4], int(mm), int(dd))
                who = EXP.get(iso)
                line = ' '.join(r)
                if who:
                    if (len(r) < 4) or (who not in line):
                        bad.append((iso, who, line[:80]))
                else:
                    if '꿈이있는 예배 없음' not in line:
                        bad.append((iso, '없음', line[:80]))
            if ym == '2027-03':
                pg.locator('#wpWrap table.wp-dream:not(.wp-wed)').first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
                pg.screenshot(path=str(OUT / 'live-board-dream-2027-03.png'))
        check('예배 담당 — 3~12월 꿈이있는 예배 표(52주 중 3~12월 41주) 담당 순환 일치 · 다섯째 주(5/30·8/29·10/31) 없음', not bad, bad[:5])
        alltxt = pg.inner_text('body')
        check('board.html 화면 글에 사임한 전도사 이름 없음', '신창목' not in alltxt)

        # ---------- 2) 담임목사 스케줄표 — 「예배별 보기」 꿈이있는 예배 (3월) ----------
        pg.goto(SITE + '/board.html?live=' + str(int(time.time())) + '#schedule', wait_until='domcontentloaded')
        pg.wait_for_selector('#scWrap table.sc-table', timeout=30000)
        pg.wait_for_timeout(700)
        pg.click('#scMonths .uupg-chip[data-m="3"]'); pg.wait_for_timeout(500)
        pg.click('#scViews .sc-vchip[data-v="dream"]'); pg.wait_for_timeout(500)
        dlist = pg.locator('#scWrap table tbody tr').all_inner_texts()
        flat = [' '.join(x.split()) for x in dlist]
        check('스케줄표 「꿈이있는 예배」 보기 3월 — 4줄 · 3/7 김성미 · 3/14 전미영 · 3/21 전자옥 · 3/28 박재용',
              len(flat) == 4 and '김성미 목사' in flat[0] and '전미영 강도사' in flat[1] and '전자옥 전도사' in flat[2] and '박재용 목사' in flat[3]
              and '신창목' not in ' '.join(flat), flat[:4])
        pg.evaluate("window.scrollTo(0, document.querySelector('#scViews').getBoundingClientRect().top + window.scrollY - 12)"); pg.wait_for_timeout(200)
        pg.screenshot(path=str(OUT / 'live-board-schedule-dream-2027-03.png'))
        # 5월 — 다섯째 주(5/30)는 없음
        pg.click('#scMonths .uupg-chip[data-m="5"]'); pg.wait_for_timeout(500)
        m5 = [' '.join(x.split()) for x in pg.locator('#scWrap table tbody tr').all_inner_texts()]
        check('스케줄표 「꿈이있는 예배」 보기 5월 — 5/2 김성미 · 5/9 전미영 · 5/16 전자옥 · 5/23 박재용 · 5/30 없음',
              len(m5) == 5 and '김성미 목사' in m5[0] and '박재용 목사' in m5[3] and '없음' in m5[4] and '성찬' in m5[4], m5)
        # 전체 보기 3월 — 꿈이있는 예배 줄에 새 담당
        pg.click('#scMonths .uupg-chip[data-m="3"]'); pg.wait_for_timeout(400)
        pg.click('#scViews .sc-vchip[data-v="all"]'); pg.wait_for_timeout(500)
        a3 = [' '.join(x.split()) for x in pg.locator('#scWrap table tbody tr').all_inner_texts()]
        r28 = [x for x in a3 if '3.28' in x]
        check('스케줄표 전체 보기 3/28 — 주일(부활주일·성찬)과 꿈이있는 예배 담당 박재용 목사 함께',
              bool(r28) and '꿈이있는예배' in r28[0] and '박재용 목사' in r28[0] and '성찬' in r28[0], r28[0][:200] if r28 else '')
        check('스케줄표 화면 글에 사임한 전도사 이름 없음', '신창목' not in pg.inner_text('body'))

        # ---------- 3) worship.html — 주별 「이번 주 예배와 설교 본문」 ----------
        w = ctx.new_page()
        w.goto(SITE + '/worship.html?live=' + str(int(time.time())), wait_until='domcontentloaded')
        w.wait_for_selector('#wkList .wkd', timeout=30000)
        w.wait_for_timeout(600)
        rng0 = w.inner_text('#wkRange')
        for _ in range(11):
            w.click('#wkNext'); w.wait_for_timeout(120)
        rng = w.inner_text('#wkRange'); txt = w.inner_text('#wkList')
        check('worship.html 3/21 주간 — 꿈이있는 예배(오후 2:00) 담당 전자옥 전도사', ('3.21' in txt) and ('전자옥 전도사' in txt) and ('꿈이있는 예배' in txt), (rng0, rng, txt[:160]))
        w.click('#wkNext'); w.wait_for_timeout(250)
        t28 = w.inner_text('#wkList')
        check('worship.html 3/28 주간 — 꿈이있는 예배 담당 박재용 목사 · 부활주일 · 성찬', ('박재용 목사' in t28) and ('꿈이있는 예배' in t28) and ('부활주일' in t28) and ('성찬' in t28), t28[:160])
        w.screenshot(path=str(OUT / 'live-worship-2027-03-28.png'))
        check('worship.html 글에 사임한 전도사 이름 없음', '신창목' not in w.inner_text('body'))

        # ---------- 4) admin.html — 교역자 이름 목록 · 예배 설교자 꿈이있는 예배 칸 ----------
        a = ctx.new_page()
        a.goto(SITE + '/admin.html?live=' + str(int(time.time())), wait_until='domcontentloaded')
        a.fill('#admKey', 'Church0515'); a.click('#admGo')
        a.wait_for_selector('#admApp:not([hidden])', timeout=30000)
        a.wait_for_timeout(1200)
        html = a.content()
        a.click('.ms-tab[data-atab="worship"]'); a.wait_for_timeout(1200)
        picks = a.evaluate("[...document.querySelectorAll('#atabWorship [data-rs-pick]')].map(b => b.innerText.trim())")
        opts = a.evaluate("[...document.querySelectorAll('#rsStaff option')].map(o => o.value)")
        check('admin.html — 교역자 이름 빠른 선택·datalist 가 네 교역자만 (사임한 전도사 없음 · 코드 2469 없음)',
              sorted(set(picks)) == sorted(['박재용 목사', '김성미 목사', '전미영 강도사', '전자옥 전도사']) and opts == ['박재용 목사', '김성미 목사', '전미영 강도사', '전자옥 전도사']
              and ('2469' not in html) and ("RS_STAFF = ['박재용 목사', '김성미 목사', '전미영 강도사', '전자옥 전도사']" in html), (sorted(set(picks)), opts))
        a.click('.ms-tab[data-atab="sermon"]'); a.wait_for_timeout(1500)
        # 3월로 이동
        m = a.inner_text('#smMonthLbl')
        for _ in range(12):
            if '3월' in a.inner_text('#smMonthLbl'):
                break
            a.click('#smNext'); a.wait_for_timeout(350)
        w3 = a.locator('#smTable .rs-week[data-week="2027-03-28"]')
        w3s = w3.count()
        txt3 = w3.inner_text() if w3s else ''
        check('admin 「예배 설교자」 3/28 — 현천식품 준비 예배와 꿈이있는 예배(담당 박재용 목사) 함께',
              w3s == 1 and w3.locator('[data-rs-svc="hc"]').count() == 1 and w3.locator('[data-rs-svc="dream"]').count() == 1 and '박재용 목사' in txt3, (m, txt3[:200]))
        for _ in range(2):
            a.click('#smNext'); a.wait_for_timeout(350)
        w5 = a.locator('#smTable .rs-week[data-week="2027-05-30"]')
        txt5 = w5.inner_text() if w5.count() else ''
        check('admin 「예배 설교자」 5/30(다섯째 주) — 현천식품만 · 꿈이있는 예배 칸 없음 (설교 계획 「없음」)',
              w5.count() == 1 and w5.locator('[data-rs-svc="hc"]').count() == 1 and w5.locator('[data-rs-svc="dream"]').count() == 0, txt5[:200])
        a.screenshot(path=str(OUT / 'live-admin-sermon-2027-05.png'), full_page=False)

        check('JS 오류 0', len(errs) == 0, errs[:2])
        b.close()
    print('\n==== 결과: PASS %d · FAIL %d ====' % (len(PASS), len(FAIL)))
    for n, d in FAIL:
        print('  FAIL:', n, d)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    sys.exit(main())
