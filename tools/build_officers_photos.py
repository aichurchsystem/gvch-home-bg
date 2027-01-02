#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — about.html 「중직자 소개」 교역자 카드(사진 4:3 + 직분·이름)를 만든다.

사진 출처: 서울강동노회 인명부 자료 `work/dongno-photo-20261222/photos.plain.json`
  names['이름|교회'] → members[id]['photo'] (data:image/webp;base64,…)
  · 김소영 목사는 동명이인이라 반드시 '김소영A|글로벌비전' (B 아님)
  · 박재용 목사는 교회 키가 '글로벌비전교회' (다른 사람은 '글로벌비전')
사진 파일: assets/officers/2026/<이름>.webp  (400×300 · 4:3 크롭 · webp q 조절로 40KB 이하)
화면: about.html 의 <!-- OFFICERS:START --> … <!-- OFFICERS:END --> 사이를 다시 쓴다.

쓰기: python3 tools/build_officers_photos.py   (work/gvch-home-bg 기준)
"""
import base64
import io
import pathlib
import re
import sys

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
SRC = HERE.parent / 'dongno-photo-20261222' / 'photos.plain.json'
OUTDIR = HERE / 'assets' / 'officers' / '2026'
ABOUT = HERE / 'about.html'
V = '20270102a'

# (묶음, 직분, 표시 이름, 파일 이름, 인명부 키)
PEOPLE = [
    ('full', '담임목사', '박재용 목사', '박재용', '박재용|글로벌비전교회'),
    ('full', '부목사', '김성미 목사', '김성미', '김성미|글로벌비전'),
    ('full', '강도사', '전미영', '전미영', '전미영|글로벌비전'),
    ('full', '전임전도사', '전자옥 전도사', '전자옥', '전자옥|글로벌비전'),
    ('full', '파송선교사', '한상효(미국, LA)', '한상효', '한상효|글로벌비전'),
    ('full', '협동선교사', '김소영 목사(필리핀)', '김소영', '김소영A|글로벌비전'),
    ('협동목사', '협동목사', '윤숙정', '윤숙정', '윤숙정|글로벌비전'),
    ('협동목사', '협동목사', '이경민', '이경민', '이경민|글로벌비전'),
    ('협동목사', '협동목사', '이성신', '이성신', '이성신|글로벌비전'),
    ('협동목사', '협동목사', '이재희', '이재희', '이재희|글로벌비전'),
    ('협동목사', '협동목사', '한승목', '한승목', '한승목|글로벌비전'),
    ('협동목사', '협동목사', '강중현', '강중현', '강중현|글로벌비전'),
    ('협동목사', '협동목사', '하혜련', '하혜련', '하혜련|글로벌비전'),
    ('협동강도사', '협동강도사', '김경희', '김경희', '김경희|글로벌비전'),
    ('협동강도사', '협동강도사', '김명훈', '김명훈', '김명훈|글로벌비전'),
    ('협동강도사', '협동강도사', '유성아', '유성아', '유성아|글로벌비전'),
    ('협동강도사', '협동강도사', '윤소정', '윤소정', '윤소정|글로벌비전'),
    ('협동전도사', '협동전도사', '길창욱', '길창욱', '길창욱|글로벌비전'),
    ('협동전도사', '협동전도사', '김문교', '김문교', '김문교|글로벌비전'),
    ('협동전도사', '협동전도사', '김선희', '김선희', '김선희|글로벌비전'),
    ('협동전도사', '협동전도사', '김향선', '김향선', '김향선|글로벌비전'),
    ('협동전도사', '협동전도사', '김희경', '김희경', '김희경|글로벌비전'),
    ('협동전도사', '협동전도사', '전소희', '전소희', '전소희|글로벌비전'),
]
COOP_CATS = ['협동목사', '협동강도사', '협동전도사']

# 평신도 중직자 — 사진은 목사님이 보내신 파일(2026-12-26 첨부). 인명부에 진영옥 권사는 없다.
LAY_PEOPLE = [
    ('장로', '백형대', '백형대', 'attachments/2026-12-26/백형대3-4-d5b6fdc122a74bcdb11bdd5312446c3b.jpg'),
    ('권사', '진영옥', '진영옥', 'attachments/2026-12-26/진영옥3--758cac764c894760982f5d679aefce11.jpg'),
]
ROOT = HERE.parent.parent                      # /workspace


def data_url_to_image(url):
    head, b64 = url.split(',', 1)
    if 'webp' in head:
        pass
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert('RGB')


def crop43(im, top_bias=0.18):
    """4:3 로 크롭. 세로 사진은 얼굴이 위쪽에 있으므로 위를 살짝 남기고 자른다."""
    w, h = im.size
    if w * 3 > h * 4:                      # 가로가 더 길면 좌우를 자른다
        cw = int(round(h * 4 / 3))
        x0 = (w - cw) // 2
        return im.crop((x0, 0, x0 + cw, h))
    ch = int(round(w * 3 / 4))             # 세로가 더 길면 위아래를 자른다
    y0 = int(round((h - ch) * top_bias))
    return im.crop((0, y0, w, y0 + ch))


def save_webp(im, path, max_kb=40):
    im = im.resize((400, 300), Image.LANCZOS)
    best = None
    for q in (82, 78, 74, 70, 66, 62, 58, 54, 50):
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=q, method=6)
        best = buf.getvalue()
        if len(best) <= max_kb * 1024:
            return best, q
    return best, 50


def card_html(group, role, name, stem):
    alt = f'{role} {name}'
    fb = re.sub(r'\(.*?\)|\s*목사$|\s*전도사$', '', name).strip() or name
    return (
        '            <li class="ostaff-item">'
        f'<figure class="ostaff-ph">'
        f'<img src="assets/officers/2026/{stem}.webp?v={V}" alt="{alt}" width="400" height="300" loading="lazy" '
        f'onerror="this.hidden=true;this.nextElementSibling.classList.add(\'on\')">'
        f'<span class="ostaff-fb" aria-hidden="true">{fb}</span>'
        f'</figure>'
        f'<span class="ol-role">{role}</span><strong class="ol-name">{name}</strong>'
        '</li>'
    )


def build_block():
    out = []
    full = [p for p in PEOPLE if p[0] == 'full']
    out.append('        <h5 class="ostaff-h">전임 교역자</h5>')
    out.append('        <ul class="ostaff-grid ostaff-full">')
    for g, role, name, stem, key in full[:4]:
        out.append(card_html(g, role, name, stem))
    out.append('        </ul>')
    out.append('        <h5 class="ostaff-h">선교사</h5>')
    out.append('        <ul class="ostaff-grid ostaff-full">')
    for g, role, name, stem, key in full[4:]:
        out.append(card_html(g, role, name, stem))
    out.append('        </ul>')
    out.append('        <h5 class="ostaff-h">협동 교역자</h5>')
    for cat in COOP_CATS:
        rows = [p for p in PEOPLE if p[0] == cat]
        out.append(f'        <div class="ostaff-cat"><h6>{cat}</h6>')
        out.append('        <ul class="ostaff-grid ostaff-coop">')
        for g, role, name, stem, key in rows:
            out.append(card_html(g, role, name, stem))
        out.append('        </ul></div>')
    return '\n'.join(out)


def build_lay_block():
    out = ['        <ul class="ostaff-grid ostaff-full ostaff-lay">']
    for role, name, stem, _ in LAY_PEOPLE:
        out.append(card_html('lay', role, name, stem))
    out.append('        </ul>')
    out.append('        <p class="ol-ph-line"><b>서리집사 · 권찰</b>명단은 공개 동의를 받은 뒤 게시합니다 (자리표)</p>')
    return '\n'.join(out)


def main():
    data = __import__('json').loads(SRC.read_text(encoding='utf-8'))
    names, members = data['names'], data['members']
    OUTDIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for g, role, name, stem, key in PEOPLE:
        mid = names.get(key)
        if not mid:
            raise SystemExit(f'인명부에 없음: {key}')
        url = members.get(mid, {}).get('photo', '')
        if not url.startswith('data:image'):
            raise SystemExit(f'사진 없음: {key}')
        im = data_url_to_image(url)
        webp, q = save_webp(crop43(im), OUTDIR / f'{stem}.webp')
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 400x300 q{q} {len(webp)//1024}KB  ({key})')

    # 평신도 중직자 사진
    for role, name, stem, rel in LAY_PEOPLE:
        im = Image.open(ROOT / rel).convert('RGB')
        webp, q = save_webp(crop43(im), OUTDIR / f'{stem}.webp')
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 400x300 q{q} {len(webp)//1024}KB  ({rel})')

    html = ABOUT.read_text(encoding='utf-8')
    start, end = '<!-- OFFICERS:START -->', '<!-- OFFICERS:END -->'
    if start not in html or end not in html:
        raise SystemExit('about.html 에 <!-- OFFICERS:START --> / <!-- OFFICERS:END --> 표시가 없습니다')
    new = re.sub(re.escape(start) + r'.*?' + re.escape(end), start + '\n' + build_block() + '\n        ' + end, html, flags=re.S)
    ls, le = '<!-- LAY:START -->', '<!-- LAY:END -->'
    if ls not in new or le not in new:
        raise SystemExit('about.html 에 <!-- LAY:START --> / <!-- LAY:END --> 표시가 없습니다')
    new = re.sub(re.escape(ls) + r'.*?' + re.escape(le), ls + '\n' + build_lay_block() + '\n        ' + le, new, flags=re.S)
    if new != html:
        ABOUT.write_text(new, encoding='utf-8')
    print(f'교역자 {len(PEOPLE)}명 + 평신도 중직자 {len(LAY_PEOPLE)}명 · 사진 합계 {total//1024}KB · about.html 카드 갱신')


if __name__ == '__main__':
    sys.exit(main())
