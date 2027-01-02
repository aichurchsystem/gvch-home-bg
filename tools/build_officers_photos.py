#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — about.html 「동역자 소개」 사진 카드(세로 3:4 + 아래 직분·이름 띠)를 만든다.

2027-01-02 목사님 지시(새 방침):
- 누끼(rembg)·배경 합성·늘임·흐림 없이 **각자 원본 사진의 배경을 그대로** 둔다.
- 세로 3:4(가로 300 · 세로 400) 틀에 **비율을 유지한 크롭**으로 꽉 채운다(얼굴·어깨 잘림 최소).
  · 원본이 3:4보다 넓으면 좌우를 가운데 기준으로 조금 자르고,
    원본이 3:4보다 좁으면(세로로 김) 아래쪽을 잘라 머리 위 여백을 그대로 둔다.
  · 얼굴은 카드 높이의 40~50% 안팎, 머리 위 여백은 짧게 — 원본 구도를 그대로 살린다.
- 카드: 사진 아래에 이름(굵게)·직분 리본(HTML: figure.ostaff-card > div.ostaff-ph + figcaption.ostaff-cap).
  · 2027-01-02 재디자인: 13열 한 판(묶음 = section.ogroup > h6.og-h + ul.ogrid), 이름이 첫 줄·직분이 둘째 줄.
  · 선교사 둘은 긴 괄호(미국, LA)·(필리핀)를 직분 줄로 옮겨 작은 카드에서도 잘리지 않게 한다.

사진 출처: 서울강동노회 인명부 자료 `work/dongno-photo-20261222/photos.plain.json`
  names['이름|교회'] → members[id]['photo'] (data:image/webp;base64,…)
  · 김소영 목사는 동명이인이라 반드시 '김소영A|글로벌비전' (B 아님)
  · 박재용 목사는 교회 키가 '글로벌비전교회' (다른 사람은 '글로벌비전')
평신도 중직자(백형대 장로·진영옥 권사): 2026-12-26 목사님 첨부 사진
담임목사 소개 공식 사진: assets/pastor-official.jpg → assets/officers/2026/pastor-official.webp

쓰기: python3 tools/build_officers_photos.py   (work/gvch-home-bg 기준)
"""
import base64
import io
import json
import pathlib
import re
import sys

from PIL import Image, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent.parent          # work/gvch-home-bg
ROOT = HERE.parent.parent                                      # /workspace
SRC = HERE.parent / 'dongno-photo-20261222' / 'photos.plain.json'
OUTDIR = HERE / 'assets' / 'officers' / '2026'
ABOUT = HERE / 'about.html'
V = '20270102e'

OUT_W, OUT_H = 300, 400                                        # 세로 3:4

# (묶음, 직분, 표시 이름, 파일 이름, 인명부 키)
PEOPLE = [
    ('full', '담임목사', '박재용 목사', '박재용', '박재용|글로벌비전교회'),
    ('full', '부목사', '김성미 목사', '김성미', '김성미|글로벌비전'),
    ('full', '강도사', '전미영', '전미영', '전미영|글로벌비전'),
    ('full', '전임전도사', '전자옥 전도사', '전자옥', '전자옥|글로벌비전'),
    ('full', '파송선교사 · 미국 LA', '한상효', '한상효', '한상효|글로벌비전'),
    ('full', '협동선교사 · 필리핀', '김소영 목사', '김소영', '김소영A|글로벌비전'),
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
EXTRA = [('담임목사 공식', '박재용 목사', 'pastor-official', HERE / 'assets' / 'pastor-official.jpg')]


def data_url_to_image(url):
    _, b64 = url.split(',', 1)
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert('RGB')


def crop34(im):
    """3:4(가로:세로) 비율로 비율 유지 크롭 — 원본 배경 그대로, 늘이기·자르기 최소.
    넓으면 좌우 가운데 기준으로, 좁으면(세로로 김) 아래쪽을 잘라 머리 위 여백을 지킨다."""
    w, h = im.size
    target = OUT_W / OUT_H
    if abs(w / h - target) < 0.01:
        return im
    if w / h > target:                       # 원본이 더 넓다 → 좌우 크롭
        nw = int(round(h * target))
        x0 = (w - nw) // 2
        return im.crop((x0, 0, x0 + nw, h))
    nh = int(round(w / target))              # 원본이 더 좁다 → 아래쪽 크롭(머리 위 여백 유지)
    return im.crop((0, 0, w, nh))


def compose34(im):
    """3:4 크롭 → 300×400 리사이즈. 저해상 원본은 약하게 샤픈."""
    c = crop34(im)
    low = min(c.size) < 240
    out = c.resize((OUT_W, OUT_H), Image.LANCZOS)
    if low:
        out = out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=55, threshold=2))
    return out


def save_webp(im, max_kb=45):
    """webp. 45KB 를 넘으면 품질을 낮춘다."""
    best, bq = None, 82
    for q in (82, 78, 74, 70, 66, 62, 58, 54, 50):
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=q, method=6)
        best, bq = buf.getvalue(), q
        if len(best) <= max_kb * 1024:
            break
    return best, bq


def card_html(role, name, stem):
    alt = f'{role.split(" · ")[0]} {name}'
    fb = re.sub(r'\(.*?\)|\s*목사$|\s*전도사$', '', name).strip() or name
    return (
        '          <li class="ostaff-item">'
        '<figure class="ostaff-card">'
        f'<div class="ostaff-ph">'
        f'<img src="assets/officers/2026/{stem}.webp?v={V}" alt="{alt}" width="{OUT_W}" height="{OUT_H}" loading="lazy" '
        f'onerror="this.hidden=true;this.nextElementSibling.classList.add(\'on\')">'
        f'<span class="ostaff-fb" aria-hidden="true">{fb}</span>'
        '</div>'
        f'<figcaption class="ostaff-cap"><strong class="ol-name">{name}</strong><span class="ol-role">{role}</span></figcaption>'
        '</figure></li>'
    )


def group_html(n, label, rows, extra_cls=''):
    cls = 'ogroup' + (f' {extra_cls}' if extra_cls else '')
    out = [f'    <section class="{cls}" style="--n:{n}"><h6 class="og-h">{label}</h6>',
           '      <ul class="ogrid">']
    for g, role, name, stem, key in rows:
        out.append(card_html(role, name, stem))
    out.append('      </ul>')
    out.append('    </section>')
    return out


def build_block():
    out = []
    full = [p for p in PEOPLE if p[0] == 'full']
    out += group_html(4, '전임 교역자', full[:4])
    out += group_html(2, '선교사', full[4:])
    for cat in COOP_CATS:
        rows = [p for p in PEOPLE if p[0] == cat]
        out += group_html(len(rows), cat, rows)
    return '\n'.join(out)


def build_lay_block():
    out = ['    <section class="ogroup ogroup-lay" style="--n:3"><h6 class="og-h">평신도 중직자</h6>',
           '      <ul class="ogrid">']
    for role, name, stem, _ in LAY_PEOPLE:
        out.append(card_html(role, name, stem))
    out.append('        <li class="ostaff-item"><div class="oslot"><b>서리집사 · 권찰</b>명단은 공개 동의를 받은 뒤 게시합니다 (자리표)</div></li>')
    out.append('      </ul>')
    out.append('    </section>')
    return '\n'.join(out)


def main():
    data = json.loads(SRC.read_text(encoding='utf-8'))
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
        out = compose34(im)
        webp, q = save_webp(out)
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 300x400 (3:4) q{q} {len(webp)//1024}KB  ({key})')

    for role, name, stem, rel in LAY_PEOPLE:
        im = Image.open(ROOT / rel).convert('RGB')
        out = compose34(im)
        webp, q = save_webp(out)
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 300x400 (3:4) q{q} {len(webp)//1024}KB  ({rel})')

    for role, name, stem, path in EXTRA:
        im = Image.open(path).convert('RGB')
        out = compose34(im)
        webp, q = save_webp(out)
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 300x400 (3:4) q{q} {len(webp)//1024}KB  ({path.name})')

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
    print(f'교역자 {len(PEOPLE)}명 + 평신도 중직자 {len(LAY_PEOPLE)}명 + 담임목사 공식 1장 · 사진 합계 {total//1024}KB · about.html 카드 갱신')


if __name__ == '__main__':
    sys.exit(main())
