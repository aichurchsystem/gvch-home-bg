#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""about.html 「사역자 소개」 오른쪽 강의 사진 — 2027-01-02 히어로 그림에서 목사님 상반신만 누끼.

원본: attachments/2027-01-02/photo-424e7a64220f470687f0ada6dc3f9728.jpg (1912×1150 — 밤하늘 교회 건물 +
      「예배는 잃어버린 중심을 되찾는 것이다 –박재용 목사–」 + 오른쪽 상반신).
하는 일: 오른쪽 상반신 영역(1250,420)-(1912,1150)을 잘라 rembg `u2net_human_seg` 로 누끼 →
        가장자리 색을 안쪽 색으로 채워(defringe) 밤하늘 파란 테를 지우고 → 알파를 살짝 조인다.
출력: work/pastor-hero/pastor-hero.png (투명 PNG, 537×666)
      assets/pastor-hero.webp  (페이지에서 쓰는 파일 — CSS 마스크로 오른쪽·아래를 배경에 스며들게 한다)
배경(교회 건물만 남긴 밤하늘 판 `assets/guide-bg.jpg`)은 `images --edit` 로 만든 그림(README 참고).

쓰기: python3 tools/build_pastor_hero.py   (work/gvch-home-bg 기준)
"""
import pathlib

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent.parent
ROOT = HERE.parent.parent
HERO = ROOT / 'attachments' / '2027-01-02' / 'photo-424e7a64220f470687f0ada6dc3f9728.jpg'
OUT_DIR = ROOT / 'work' / 'pastor-hero'
OUT_PNG = OUT_DIR / 'pastor-hero.png'
OUT_WEBP = HERE / 'assets' / 'pastor-hero.webp'


def main():
    from rembg import new_session, remove

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    im = Image.open(HERO).convert('RGB')
    crop = im.crop((1250, 420, 1912, 1150))
    cut = remove(crop, session=new_session('u2net_human_seg')).convert('RGBA')

    arr = np.array(cut).astype(np.float32)
    rgb, al = arr[:, :, :3], arr[:, :, 3] / 255.0
    core = (al >= 0.95).astype(np.float32)
    # 안쪽 색을 고르게 번지게 한 색판 (normalized convolution) — 가장자리 픽셀 색을 이걸로 바꾼다
    num = np.stack([ndi.gaussian_filter(rgb[:, :, c] * core, sigma=4.0) for c in range(3)], axis=-1)
    den = ndi.gaussian_filter(core, sigma=4.0)[:, :, None] + 1e-6
    fill = num / den
    dist = ndi.distance_transform_edt(core < 0.5)
    rim = (al > 0) & (core < 0.5) & (dist <= 7)
    rgb2 = rgb.copy()
    rgb2[rim] = fill[rim]
    a2 = np.clip((al - 0.20) / 0.80, 0, 1)
    aim = Image.fromarray((a2 * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    out = Image.fromarray(np.dstack([rgb2, np.array(aim)]).astype(np.uint8), 'RGBA')
    ys, xs = np.where(np.array(aim) > 8)
    out = out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    out.save(OUT_PNG)
    out.save(OUT_WEBP, 'WEBP', quality=86, method=6)
    print('saved', OUT_PNG.name, out.size, '· assets/pastor-hero.webp', OUT_WEBP.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
