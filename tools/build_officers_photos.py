#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지 — about.html 「중직자 소개」 교역자 카드(사진 4:3 + 직분·이름)를 만든다.

사진 출처: 서울강동노회 인명부 자료 `work/dongno-photo-20261222/photos.plain.json`
  names['이름|교회'] → members[id]['photo'] (data:image/webp;base64,…)
  · 김소영 목사는 동명이인이라 반드시 '김소영A|글로벌비전' (B 아님)
  · 박재용 목사는 교회 키가 '글로벌비전교회' (다른 사람은 '글로벌비전')
사진 파일: assets/officers/2026/<이름>.webp — 400×300 **4:3 완성본**
  · 사진을 자르지 않고(원본 비율 그대로) 가운데에 올리고, 좌우 빈 자리는 같은 사진을 크게 늘여 흐리게 깐 배경으로 채운다.
  · 얼굴 크기는 전자옥 전도사 원본(354×472)의 머리 끝~턱 비율(R_REF 0.46)에 맞춰 통일 — 얼굴이 큰 사진은 사진을 더 작게 올린다(FACE_RATIO).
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

# 얼굴 크기 통일 (2027-01-02 목사님 지시) — 전자옥 전도사 원본(354×472)에서 머리 끝~턱이 세로의 약 46%.
# 각 원본 사진의 머리 끝~턱 비율(세로에 대해, 10% 눈금 시트로 셈). 이보다 얼굴이 큰 사진은 줄여서 맞춘다.
R_REF = 0.46
FACE_RATIO = {
    '박재용': 0.58, '김성미': 0.52, '전미영': 0.41, '전자옥': 0.46, '한상효': 0.50, '김소영': 0.49,
    '윤숙정': 0.41, '이경민': 0.49, '이성신': 0.49, '이재희': 0.49, '한승목': 0.57, '강중현': 0.50,
    '하혜련': 0.48, '김경희': 0.48, '김명훈': 0.59, '유성아': 0.51, '윤소정': 0.50,
    '길창욱': 0.46, '김문교': 0.52, '김선희': 0.53, '김향선': 0.48, '김희경': 0.53, '전소희': 0.46,
    '백형대': 0.59, '진영옥': 0.66,
}


def data_url_to_image(url):
    head, b64 = url.split(',', 1)
    if 'webp' in head:
        pass
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert('RGB')


def compose43(im, stem, out_w=400, out_h=300, blur=14):
    """4:3 완성본 — 사진을 자르지 않고(원본 비율 그대로) 가운데에 올리고,
    좌우 빈 자리는 같은 사진을 크게 늘여 흐리게 깐 배경으로 채운다.
    얼굴 크기는 전자옥 사진 비율(R_REF)에 맞춘다 — 얼굴이 큰 사진은 사진을 더 작게(상반신이 더 보이게) 올린다."""
    from PIL import ImageEnhance, ImageFilter
    w, h = im.size
    scale = max(out_w / w, out_h / h)
    bw, bh = int(round(w * scale)), int(round(h * scale))
    bg = im.resize((bw, bh), Image.LANCZOS)
    x0, y0 = (bw - out_w) // 2, (bh - out_h) // 2
    bg = bg.crop((x0, y0, x0 + out_w, y0 + out_h)).filter(ImageFilter.GaussianBlur(blur))
    bg = ImageEnhance.Brightness(bg).enhance(0.88)
    canvas = bg.copy()
    r = FACE_RATIO.get(stem, R_REF)
    fh = out_h if r <= R_REF else int(round(out_h * R_REF / r))
    fw = int(round(w * fh / h))
    if fw > out_w:                                 # 가로 사진이면 가로에 맞춘다
        fw = out_w
        fh = int(round(h * fw / w))
    fg = im.resize((fw, fh), Image.LANCZOS)
    canvas.paste(fg, ((out_w - fw) // 2, (out_h - fh) // 2))
    return canvas


def save_webp(im, path, max_kb=40):
    """비율을 그대로 두고 webp 로. 40KB 를 넘으면 품질을 낮춘다."""
    best = None
    for q in (84, 80, 76, 72, 68, 64, 60, 56, 52, 48):
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=q, method=6)
        best = buf.getvalue()
        if len(best) <= max_kb * 1024:
            return best, q
    return best, 48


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
        webp, q = save_webp(compose43(im, stem), OUTDIR / f'{stem}.webp')
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 400x300(4:3 완성) q{q} {len(webp)//1024}KB  ({key})')

    # 평신도 중직자 사진
    for role, name, stem, rel in LAY_PEOPLE:
        im = Image.open(ROOT / rel).convert('RGB')
        webp, q = save_webp(compose43(im, stem), OUTDIR / f'{stem}.webp')
        (OUTDIR / f'{stem}.webp').write_bytes(webp)
        total += len(webp)
        print(f'{role:8s} {name:18s} {im.size[0]}x{im.size[1]} → 400x300(4:3 완성) q{q} {len(webp)//1024}KB  ({rel})')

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
