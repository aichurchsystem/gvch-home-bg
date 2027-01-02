#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""담임목사 스케줄표 2027 — 정적 바탕 자료(admin-data/schedule-2027.js)를 만든다.

원본:
  work/gvch-교육자앱/2027-목회스케줄.json  — 2027 목회 스케줄 (recurring 16 · events 122)
  work/gvch-교육자앱/app/data/plan-2027.json — 2027년 설교 계획 574건
         (새벽 365 · 주일 52 · 꿈이있는예배 52 · 수요 52 · 철야 53)

더한 것(2027-01-02 목사님 지시):
  · 매월 마지막 주 토요일 「사역자 회의 (교육자 회의)」 — 달마다 12건, 오렌지 강조(hl)
  · 매월 둘째 주 · 넷째 주 토요일 10:00 「지포코스 예배」 — 정기 일정에 한 줄(요일·시간) + 2027년 24회 날짜 일정
    (gvmission.org 예배 안내 「매월 둘째·넷째 주 G/FOCUS 예배 토요일 오전 10:00」 · 이름 표기는 확인 필요)
  · 「GV청소년선교회 사역 예배」 → 「GV 청소년 선교회 사역자 예배」(목사님 표기)
  · 매월 첫째 주 줌 새벽 예배 — 정기 일정 이름에 「(매월 첫째 주)」 붙임

쓰기: python3 tools/build_schedule_2027.py   (work/gvch-home-bg 기준)
"""
import json, pathlib, calendar, datetime

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
EDU = HERE.parent / 'gvch-교육자앱'
SRC_SCHED = EDU / '2027-목회스케줄.json'
SRC_PLAN = EDU / 'app/data/plan-2027.json'
OUT = HERE / 'admin-data/schedule-2027.js'


def last_saturday(year, month):
    d = datetime.date(year, month, calendar.monthrange(year, month)[1])
    while d.weekday() != 5:
        d -= datetime.timedelta(days=1)
    return d


def focus_saturdays(year, month):
    """매월 둘째 주 · 넷째 주 토요일 (1일이 토요일인 달도 달력 기준 순번 그대로)."""
    sats = [datetime.date(year, month, d) for d in range(1, calendar.monthrange(year, month)[1] + 1)
            if datetime.date(year, month, d).weekday() == 5]
    return [sats[i] for i in (1, 3) if len(sats) > i]


def main():
    sched = json.loads(SRC_SCHED.read_text(encoding='utf-8'))
    plan = json.loads(SRC_PLAN.read_text(encoding='utf-8'))

    # ---------- 정기 일정 ----------
    recurring = []
    for i, r in enumerate(sched['recurring'], 1):
        it = {
            'id': 'r%02d' % i,
            'title': r['title'],
            'category': r.get('category') or '정기예배',
            'rule': r.get('rule') or '',
            'time': r.get('time') or '',
            'location': r.get('place') or '',
            'note': (r.get('note') or '').strip(),
        }
        if r.get('needsConfirmation'):
            it['nc'] = 1
        if it['title'] == 'GV청소년선교회 사역 예배':
            it['title'] = 'GV 청소년 선교회 사역자 예배'
            it['note'] = (it['note'] + ' · 캘린더 표기: GV청소년선교회 사역 예배').strip(' ·')
        if it['title'] == '줌 새벽 예배':
            it['title'] = '줌 새벽 예배 (매월 첫째 주)'
            it['note'] = it['note'].replace('[확인 필요] 12월 첫 주는 캘린더에 없음', '12월 첫 주는 캘린더에 없어 같은 규칙으로 11/29~12/4에 넣음 [확인 필요]')
            it['note'] = (it['note'] + ' · 홈페이지 예배 안내 표기: 매월 첫째 주 ZOOM 새벽예배 오전 5:30').strip(' ·')
        recurring.append(it)

    # 목사님 추가 정기 일정 (2027-01-02)
    recurring.append({
        'id': 'r17',
        'title': '지포코스 예배',
        'category': '정기예배',
        'rule': '매월 둘째 주 · 넷째 주 토요일',
        'time': '10:00',
        'location': '글로벌비전교회',
        'note': 'G/FOCUS — 표기 확인 · gvmission.org 예배 안내 「매월 둘째·넷째 주 G/FOCUS 예배 토요일 오전 10:00」 · 2027년 24회 달별 표에 날짜별로 수록',
        'nc': 1,
    })
    recurring.append({
        'id': 'r18',
        'title': '사역자 회의 (교육자 회의)',
        'category': '사역자 회의',
        'rule': '매월 마지막 주 토요일',
        'time': '',
        'location': '글로벌비전교회',
        'note': '1월 30일(토) 시작 — 매월 마지막 주 토요일',
        'hl': 1,
    })

    # ---------- 날짜 일정 ----------
    raw = []
    for e in sched['events']:
        note = (e.get('note') or '').strip()
        if note.startswith('[확인 필요]'):
            note = note[len('[확인 필요]'):].strip()
        it = {'date': e['date']}
        if e.get('endDate'):
            it['endDate'] = e['endDate']
        if e.get('time'):
            it['time'] = e['time']
        it['title'] = e['title']
        it['category'] = e.get('category') or ''
        if e.get('location'):
            it['location'] = e['location']
        if note:
            it['note'] = note
        if e.get('needsConfirmation'):
            it['nc'] = 1
        if it['title'] == 'GV청소년선교회 사역 예배':
            it['title'] = 'GV 청소년 선교회 사역자 예배'
            it['note'] = '매주 화요일 · 캘린더 표기: GV청소년선교회 사역 예배'
        raw.append(it)

    # 매월 첫째 주 줌 새벽 예배 — 12월 첫 주는 캘린더에 빠져 있어 같은 규칙으로 11/29(월)~12/4(토)에 넣는다 (확인 필요)
    if not any(e['title'].startswith('줌 새벽 예배 (12월') for e in raw):
        raw.append({
            'date': '2027-11-29',
            'endDate': '2027-12-04',
            'time': '05:30–06:30',
            'title': '줌 새벽 예배 (12월 첫 주)',
            'category': '정기예배',
            'location': '줌 (글로벌비전교회)',
            'note': '매월 첫째 주 월~토 05:30 · 캘린더에 빠져 있어 같은 규칙으로 넣음 — 확인 필요',
            'nc': 1,
        })

    # 매월 둘째·넷째 주 토요일 10:00 — 지포코스 예배 (gvmission.org 예배 안내 「G/FOCUS 예배 토요일 오전 10:00」 · 이름 표기는 확인 필요)
    for m in range(1, 13):
        for d in focus_saturdays(2027, m):
            raw.append({
                'date': d.isoformat(),
                'time': '10:00',
                'title': '지포코스 예배',
                'category': '정기예배',
                'location': '글로벌비전교회',
                'note': 'G/FOCUS — 표기 확인',
                'nc': 1,
            })

    # 매월 마지막 주 토요일 — 사역자 회의 (교육자 회의)
    for m in range(1, 13):
        d = last_saturday(2027, m)
        raw.append({
            'date': d.isoformat(),
            'time': '',
            'title': '사역자 회의 (교육자 회의)',
            'category': '사역자 회의',
            'location': '글로벌비전교회',
            'note': '매월 마지막 주 토요일',
            'hl': 1,
        })

    raw.sort(key=lambda x: x['date'])          # 같은 날짜는 원래 차례 그대로(안정 정렬)
    events = []
    seq = {}
    for it in raw:
        k = it['date']
        seq[k] = seq.get(k, 0) + 1
        ev = {'id': 'e%s-%02d' % (k.replace('-', ''), seq[k])}
        ev.update(it)
        events.append(ev)

    # ---------- 설교 계획 (날짜별 예배 · 본문) ----------
    order = {'새벽': 0, '주일': 1, '꿈이있는예배': 2, '수요': 3, '철야': 4}
    name = {'새벽': '새벽예배', '주일': '주일예배', '꿈이있는예배': '꿈이있는예배', '수요': '수요예배', '철야': '철야예배'}
    bydate = {}
    for e in plan['entries']:
        k = e['예배종류']
        w = {'k': name[k]}
        st = e.get('상태') or '편성'
        if k == '새벽':
            w['s'] = e.get('본문') or ''
        elif k == '주일':
            w['t'] = e.get('제목') or ''
            w['s'] = e.get('본문') or ''
            if e.get('절기'):
                w['c'] = e['절기']
            if e.get('성찬여부'):
                w['h'] = e.get('성찬의미') or 1
            if e.get('비고'):
                w['n'] = e['비고']
        elif k == '꿈이있는예배':
            if st == '없음':
                w['st'] = '없음'
            if e.get('담당'):
                w['w'] = e['담당']
            if e.get('제목'):
                w['t'] = e['제목']
            if e.get('본문'):
                w['s'] = e['본문']
            if e.get('비고'):
                w['n'] = e['비고']
        else:  # 수요 · 철야
            if e.get('강해'):
                w['g'] = e['강해']
            if e.get('제목'):
                w['t'] = e['제목']
            if e.get('본문'):
                w['s'] = e['본문']
            if e.get('절기'):
                w['c'] = e['절기']
            if st != '편성':
                w['st'] = st
            note = e.get('비고') or ''
            if st != '편성' or ('겹침' in note) or ('확인' in note):
                if note:
                    w['n'] = note
        if st == '휴무' and 'st' not in w:
            w['st'] = '휴무'
        bydate.setdefault(e['날짜'], []).append((order.get(k, 9), w))
    worship = {}
    for d in sorted(bydate):
        arr = [w for _, w in sorted(bydate[d], key=lambda x: x[0])]
        worship[d] = arr

    out = {
        'title': '2027 담임목사 스케줄표 — 글로벌비전교회',
        'year': 2027,
        'generatedAt': sched.get('generatedAt') or '2026-12-27',
        'updated': '2027-01-02',
        'source': '2027-목회스케줄.json(교육자 사역 앱 「내 일정」) · plan-2027.json(2027년 설교 계획) + 2027-01-02 목사님 추가 지시(사역자 회의 · 지포코스 예배 · ZOOM 새벽예배) · 지포코스 예배는 gvmission.org 예배 안내 「매월 둘째·넷째 주 G/FOCUS 예배 토요일 오전 10:00」 기준',
        'recurring': recurring,
        'events': events,
        'worship': worship,
    }
    js = 'window.GVCH_SCHEDULE_2027 = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
    OUT.write_text(js, encoding='utf-8')
    print('wrote', OUT, len(js.encode('utf-8')), 'bytes · 정기', len(recurring), '· 일정', len(events), '· 예배 날짜', len(worship))
    from collections import Counter
    print('events by category', Counter(e['category'] for e in events))
    print('worship total', sum(len(v) for v in worship.values()))
    print('사역자 회의', [e['date'] for e in events if e['category'] == '사역자 회의'])
    gf = [e for e in events if e['title'] == '지포코스 예배']
    print('지포코스 예배', len(gf), [e['date'] for e in gf])


if __name__ == '__main__':
    main()
