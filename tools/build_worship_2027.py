#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — 2027 예배와 설교 본문 자료(worship-2027.js)를 만든다.

같은 원본 (사역자 앱 gvch-edu 와 같은 파일):
  work/gvch-교육자앱/app/data/plan-2027.json   2027년 설교 계획 574건 (절기·기념일·제목·본문·강해·담당)
  work/gvch-교육자앱/2027-목회스케줄.json        2027 목회 스케줄 (정기 규칙 — 줌 새벽 예배 주간)

worship.html 의 「이번 주 예배와 설교 본문」 절이 이 파일(window.GVCH_WORSHIP_2027)을 읽습니다.
쓰기: python3 tools/build_worship_2027.py   (work/gvch-home-bg 기준)
"""
import json, pathlib, datetime

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
EDU = HERE.parent / 'gvch-교육자앱'
SRC_PLAN = EDU / 'app' / 'data' / 'plan-2027.json'
SRC_SCHED = EDU / '2027-목회스케줄.json'
OUT = HERE / 'worship-2027.js'

ORDER = {'새벽': 0, '주일': 1, '꿈이있는예배': 2, '수요': 3, '철야': 4}


def zoom_week(y, m):
    """매월 첫째 주 ZOOM 새벽예배 — 그 달 첫 월요일부터 토요일까지 6일 (2027-목회스케줄.json 과 같은 규칙)."""
    first = datetime.date(y, m, 1)
    mon = first + datetime.timedelta(days=(7 - first.weekday()) % 7)
    return [(mon + datetime.timedelta(days=i)).isoformat() for i in range(6)]


def main():
    plan = json.loads(SRC_PLAN.read_text(encoding='utf-8'))
    sched = json.loads(SRC_SCHED.read_text(encoding='utf-8'))

    feasts = {}
    for e in plan['entries']:
        vals = []
        if e.get('절기'):
            vals.append(e['절기'])
        for g in (e.get('기념일') or []):
            if g and g not in vals:
                vals.append(g)
        if not vals:
            continue
        cur = feasts.setdefault(e['날짜'], [])
        for v in vals:
            if v not in cur:
                cur.append(v)
    feasts = dict(sorted(feasts.items()))

    days = {}
    for e in plan['entries']:
        k = e['예배종류']
        if k not in ORDER:
            continue
        st = e.get('상태') or '편성'
        w = {'k': k}
        if e.get('제목'):
            w['t'] = e['제목']
        if e.get('본문'):
            w['s'] = e['본문']
        if k in ('수요', '철야') and e.get('강해'):
            w['g'] = e['강해']
        if e.get('절기'):
            w['c'] = e['절기']
        if k == '주일' and e.get('성찬여부'):
            w['h'] = e.get('성찬의미') or '성찬'
        if k == '꿈이있는예배' and e.get('담당'):
            w['w'] = e['담당']
        if e.get('비고') and (k == '주일' or st != '편성' or ('겹침' in (e.get('비고') or ''))):
            w['n'] = e['비고']
        if st != '편성':
            w['st'] = st
        days.setdefault(e['날짜'], []).append((ORDER[k], w))
    days_out = {}
    for d in sorted(days):
        days_out[d] = [w for _, w in sorted(days[d], key=lambda x: x[0])]

    zoom = []
    for m in range(1, 13):
        zoom.extend(zoom_week(2027, m))

    # 2027-목회스케줄.json 의 정기 예배 규칙 중 이 페이지 표에 보탤 것 (원문 그대로)
    rec = [{'title': r.get('title', ''), 'rule': r.get('rule', ''), 'time': r.get('time', ''), 'place': r.get('place', '')}
           for r in sched.get('recurring', []) if r.get('category') == '정기예배']

    out = {
        'title': '2027 예배와 설교 본문 — 글로벌비전교회',
        'updated': '2027-01-02',
        'source': 'work/gvch-교육자앱/app/data/plan-2027.json (2027 설교 계획 574건 · 2026-12-27 목사님 승인) · work/gvch-교육자앱/2027-목회스케줄.json (2027 목회 스케줄)',
        'rule': '새벽예배는 주일~금(토요일 제외) · 매월 첫째 주 ZOOM 새벽예배(그 달 첫 월요일~토요일 05:30) · 꿈이있는예배는 3월~12월 첫째 주 김성미 목사 · 둘째 주 전미영 강도사 · 셋째 주 전자옥 전도사 · 넷째 주 박재용 목사 · 다섯째 주가 있는 달(5·8·10월)은 다섯째 주 없음(성찬 예배) — 2027-01-02 목사님 지시',
        'feasts': feasts,
        'zoom': zoom,
        'days': days_out,
        'rec': rec,
    }
    js = '/* 2027 예배와 설교 본문 — tools/build_worship_2027.py 가 plan-2027.json · 2027-목회스케줄.json 에서 만든 자료 (2027-01-02) */\n'
    js += 'window.GVCH_WORSHIP_2027 = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
    OUT.write_text(js, encoding='utf-8')
    print('wrote', OUT, len(js.encode('utf-8')), 'bytes · 날짜', len(days_out), '· 절기날', len(feasts), '· zoom', len(zoom), '· rec', len(rec))
    jan = {k: len([w for w in v]) for k, v in days_out.items() if k.startswith('2027-01')}
    print('Jan entries', sum(jan.values()), 'days', len(jan))


if __name__ == '__main__':
    main()
