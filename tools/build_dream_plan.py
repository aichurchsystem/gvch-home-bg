#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 자료실 「예배 담당」 탭 꿈이있는 예배 표 — 바탕 자료(admin-data/dream-plan.js)를 만든다.

원본: work/gvch-교육자앱/app/data/plan-2027.json 의 예배종류 '꿈이있는예배' 52건
      (담당 · 제목 · 본문 · 상태 · 비고)

window.DREAM_PLAN = { 'YYYY-MM-DD': {d: 담당, t: 제목, s: 본문, st: 상태, n: 비고} }
board.html 「예배 담당」 탭(wpRender)의 「꿈이있는 예배」 표가 읽는다.

쓰기: python3 tools/build_dream_plan.py   (work/gvch-home-bg 기준)
"""
import json, pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
EDU = HERE.parent / 'gvch-교육자앱'
SRC_PLAN = EDU / 'app/data/plan-2027.json'
OUT = HERE / 'admin-data/dream-plan.js'


def main():
    plan = json.loads(SRC_PLAN.read_text(encoding='utf-8'))
    out = {}
    for e in plan['entries']:
        if e.get('예배종류') != '꿈이있는예배':
            continue
        out[e['날짜']] = {
            'd': e.get('담당', ''),
            't': e.get('제목', '') or '',
            's': e.get('본문', '') or '',
            'st': e.get('상태', '편성'),
            'n': e.get('비고', '') or '',
        }
    out = {k: out[k] for k in sorted(out)}
    body = '{' + ','.join('%s: %s' % (json.dumps(k, ensure_ascii=False),
                                       json.dumps(out[k], ensure_ascii=False, separators=(',', ': ')))
                          for k in out) + '}'
    js = ('/* 2027년 꿈이있는 예배(주일 오후 2:00) 편성 — 교육자 사역 앱 설교 계획(data/plan-2027.json)에서 뽑은 사본 (2027-01-02 갱신) */\n'
          'window.DREAM_PLAN = ' + body + ';\n')
    OUT.write_text(js, encoding='utf-8')
    n_t = sum(1 for v in out.values() if v['t'])
    print('wrote', OUT, len(js.encode('utf-8')), 'bytes ·', len(out), '주 · 제목 있는 주', n_t)
    for k, v in out.items():
        if v['t']:
            print(' ', k, v['d'], '|', v['t'], '|', v['s'])


if __name__ == '__main__':
    main()
