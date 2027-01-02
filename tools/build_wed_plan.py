#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — 2027 수요예배 편성 자료(admin-data/wed-plan.js)를 만든다.

같은 원본 (사역자 앱 gvch-edu 와 같은 파일):
  work/gvch-교육자앱/app/data/plan-2027.json   예배종류 == '수요' 52건
    (매주 수요일 19:00 — 여호수아 강해 25~65강 · 휴무 2주(9/15 추석, 9/29 총회) · 미정 9주(11~12월 다음 책),
     2026-12-27 목사님 승인)
설교자 d: 교육자 사역 앱 「예배 담당자」 Firestore roster 의 D:YYYY-MM-DD:wed / preach 값
  (2027-01-02 확인 — 편성 41주 모두 '박재용 목사'). 화면(board.html)은 roster 의 D:날짜:wed 값을 우선한다.

board.html 「예배 담당」 탭의 「수요예배」 표가 이 파일(window.WED_PLAN)을 읽습니다.
쓰기: python3 tools/build_wed_plan.py   (work/gvch-home-bg 기준)
"""
import json, pathlib, datetime

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
EDU = HERE.parent / 'gvch-교육자앱'
SRC_PLAN = EDU / 'app' / 'data' / 'plan-2027.json'
OUT = HERE / 'admin-data' / 'wed-plan.js'
PREACH = '박재용 목사'


def main():
    plan = json.loads(SRC_PLAN.read_text(encoding='utf-8'))
    out = {}
    for e in plan['entries']:
        if e.get('예배종류') != '수요':
            continue
        date = e['날짜']
        if date < '2027-01-01':
            continue
        st = e.get('상태') or '편성'
        x = {}
        if st == '편성':
            if e.get('강해'):
                x['g'] = e['강해']
            if e.get('제목'):
                x['t'] = e['제목']
            if e.get('본문'):
                x['s'] = e['본문']
            x['d'] = PREACH
        elif st == '휴무':
            x['st'] = '휴무'
            if e.get('비고'):
                x['n'] = e['비고']
        else:
            x['st'] = st
            if e.get('제목'):
                x['t'] = e['제목']
            if e.get('비고'):
                x['n'] = e['비고']
        out[date] = x

    # 확인: 2027년 수요일 52일이 모두 들어 있어야 한다
    d = datetime.date(2027, 1, 1)
    weds = []
    while d.year == 2027:
        if d.weekday() == 2:
            weds.append(d.isoformat())
        d += datetime.timedelta(days=1)
    missing = [w for w in weds if w not in out]
    if missing or len(weds) != 52:
        raise SystemExit('수요일 52일 확인 실패 — 빠짐: %s' % missing)
    cnt = {}
    for v in out.values():
        k = v.get('st', '편성')
        cnt[k] = cnt.get(k, 0) + 1
    if not (cnt.get('편성') == 41 and cnt.get('휴무') == 2 and cnt.get('미정') == 9):
        raise SystemExit('건수 확인 실패 — %s' % cnt)

    js = ('/* 2027년 수요예배(수요일 오후 7:00 · 여호수아 강해) — tools/build_wed_plan.py 가 plan-2027.json 의 수요 52건에서 뽑은 사본 (2027-01-02)\n'
          '   st: 편성 | 휴무 | 미정 · g: 강해(시리즈) · t: 제목 · s: 본문 · d: 설교자(교육자 앱 roster D:날짜:wed 기본값) · n: 비고(휴무·미정 사유) */\n'
          'window.WED_PLAN = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    OUT.write_text(js, encoding='utf-8')
    print('wrote', OUT, len(js.encode('utf-8')), 'bytes ·', len(out), '주', cnt)


if __name__ == '__main__':
    main()
