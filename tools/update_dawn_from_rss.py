#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""글로벌비전교회 홈페이지(gvchurch.kr) #dawn 최신화 — 새벽예배 · 쇼츠 · 웨스트민스터 소요리문답 107문.

유튜브 「박재용 목사 설교」 채널(UCrI-ZEvslejdMfQlIOCE_ng)의 공개 업로드를 읽어
  index.html   #dawn — 새벽예배 히어로/최근 6편, 웨스트민스터 최근 4편·안내 문구, 쇼츠 8편
  shorts.html  최신 쇼츠 8편
  assets/yt/   썸네일(maxresdefault.jpg, 없으면 hqdefault.jpg) — 새벽예배 본편 {id}.jpg,
               쇼츠 s-{id}.jpg, 웨스트민스터 {id}.jpg
을 갱신한다.

자료원
  1) YouTube Data API (OAuth 토큰 private/yt-oauth-sermon.json) — 업로드 목록 50편 + 공개상태·길이.
     토큰이 없거나 실패하면
  2) 채널 RSS(https://www.youtube.com/feeds/videos.xml?channel_id=...) 최근 15편으로 넘어간다.

쓰는 법
  python3 tools/update_dawn_from_rss.py                 # 갱신만(커밋 안 함)
  python3 tools/update_dawn_from_rss.py --push          # 갱신 + 바뀐 파일만 커밋·푸시
  python3 tools/update_dawn_from_rss.py --check         # 무엇이 바뀔지만 출력
  python3 tools/update_dawn_from_rss.py --push --message "..."

바뀐 것이 없으면 아무 파일도 쓰지 않고, --push에서도 커밋하지 않는다.
"""
import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCrI-ZEvslejdMfQlIOCE_ng"
RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
PLAYLIST_ID = "PLMHQA0525vFw"  # 웨스트민스터 107문 재생목록
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")
KST = dt.timezone(dt.timedelta(hours=9))
WEEKDAYS = "월화수목금토일"  # date.weekday(): 0=월
DAWN_THUMBS = 6   # 히어로 아래 최근 새벽예배 편수
WEST_SHOW = 4     # 웨스트민스터 카드에 보여 줄 최신 편수
SHORTS_SHOW = 8   # 쇼츠 목록 편수


# ----------------------------------------------------------------------------- 자료원
def _get(url, headers=None, timeout=40):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _kst(iso_str):
    s = iso_str.strip().replace("Z", "+00:00")
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(KST)


def _dur_seconds(iso_dur):
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?$", iso_dur or "")
    if not m:
        return None
    h, mi, se = m.group(1), m.group(2), m.group(3)
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(se or 0)


def fetch_via_api(token_path):
    """OAuth 토큰으로 이 채널의 최근 업로드(최대 100편)를 읽는다. 실패하면 예외."""
    c = json.loads(Path(token_path).read_text(encoding="utf-8"))
    data = urllib.parse.urlencode({
        "client_id": c["client_id"],
        "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"],
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    tok = json.load(urllib.request.urlopen(req, timeout=30))["access_token"]
    hdr = {"Authorization": "Bearer " + tok, "User-Agent": UA}

    def get(u):
        return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=60))

    ch = get("https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true")
    items = ch.get("items", [])
    if not items or items[0].get("id") != CHANNEL_ID:
        raise RuntimeError("토큰 채널이 %s 가 아닙니다: %s" % (CHANNEL_ID, [i.get("id") for i in items]))
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    raw, token, pages = [], None, 0
    while pages < 2:
        u = ("https://www.googleapis.com/youtube/v3/playlistItems?part=snippet,contentDetails"
             "&maxResults=50&playlistId=" + uploads)
        if token:
            u += "&pageToken=" + token
        d = get(u)
        for it in d.get("items", []):
            s = it["snippet"]
            raw.append({"id": it["contentDetails"]["videoId"], "title": s["title"],
                        "published": _kst(s["publishedAt"]),
                        "desc": s.get("description", ""), "rss_short": None})
        token = d.get("nextPageToken")
        pages += 1
        if not token:
            break

    info = {}
    ids = [v["id"] for v in raw]
    for i in range(0, len(ids), 50):
        u = ("https://www.googleapis.com/youtube/v3/videos?part=contentDetails,status&id="
             + ",".join(ids[i:i + 50]))
        for it in get(u).get("items", []):
            info[it["id"]] = {
                "privacy": it.get("status", {}).get("privacyStatus"),
                "dur": _dur_seconds(it.get("contentDetails", {}).get("duration")),
            }
    out = []
    for v in raw:
        it = info.get(v["id"])
        if not it or it["privacy"] != "public":
            continue  # 비공개·일부공개는 싣지 않는다
        v["dur"] = it["dur"]
        out.append(v)
    return out


def fetch_via_rss():
    """RSS(최근 15편, 공개 영상만). 링크 모양으로 쇼츠/일반을 가른다."""
    body = None
    last = None
    for attempt in range(3):
        try:
            body = _get(RSS_URL, headers={"User-Agent": UA, "Accept-Language": "ko,en;q=0.8"})
            break
        except Exception as e:  # YouTube 503 등 — 잠깐 쉬고 다시
            last = e
            time.sleep(2 + attempt * 2)
    if body is None:
        raise RuntimeError("RSS를 읽지 못했습니다: %s" % last)
    ns = {"a": "http://www.w3.org/2005/Atom",
          "yt": "http://www.youtube.com/xml/schemas/2015",
          "media": "http://search.yahoo.com/mrss/"}
    root = ET.fromstring(body)
    out = []
    for e in root.findall("a:entry", ns):
        vid = e.find("yt:videoId", ns).text
        link = ""
        for l in e.findall("a:link", ns):
            if l.get("rel") == "alternate":
                link = l.get("href", "")
        grp = e.find("media:group", ns)
        desc = ""
        if grp is not None and grp.find("media:description", ns) is not None:
            desc = grp.find("media:description", ns).text or ""
        out.append({"id": vid, "title": e.find("a:title", ns).text or "",
                    "published": _kst(e.find("a:published", ns).text), "desc": desc,
                    "rss_short": ("/shorts/" in link), "dur": None})
    return out


def load_videos(token_paths):
    for tp in token_paths:
        if tp and Path(tp).is_file():
            try:
                vids = fetch_via_api(tp)
                if vids:
                    return vids, "api:%s" % tp
            except Exception as e:
                print("[warn] API 실패 → RSS로 넘어갑니다: %s" % str(e)[:200], file=sys.stderr)
    return fetch_via_rss(), "rss"


# ----------------------------------------------------------------------------- 분류
RE_MAIN = re.compile(r"^새벽예배\s*\|\s*(.+?)\s*\|\s*박재용\s*목사\s*$")
RE_DAWN_SHORT = re.compile(r"^(.+?)\s*\|\s*새벽예배\s*\|\s*박재용\s*목사\s*$")
RE_WEST = re.compile(r"^웨스트민스터\s*소요리문답\s*107문\s*[—–\-]\s*(.+?)\s*\|\s*(.+?)\s*$")
RE_WEST_N = re.compile(r"^제\s*(\d+)\s*문\s*(\d+)\s*$")


def canon_passage(text):
    """'마태복음 1:18-1:25' / '마태복음-1-18-1-25' → ('마태복음 1:18-25', '마태복음|1:18-25')."""
    t = (text or "").strip()
    m = re.match(r"^(.*?)[\s\-]+(\d+)\s*[:\-]\s*(\d+)\s*[-–~]\s*(?:(\d+)\s*[:\-]\s*)?(\d+)\s*$", t)
    if not m:
        return t, None
    book = re.sub(r"[\s\-]+", " ", m.group(1)).strip()
    ch, v1 = int(m.group(2)), int(m.group(3))
    ch2 = int(m.group(4)) if m.group(4) else ch
    v2 = int(m.group(5))
    if ch == ch2:
        return "%s %d:%d-%d" % (book, ch, v1, v2), "%s|%d:%d-%d" % (book, ch, v1, v2)
    return "%s %d:%d-%d:%d" % (book, ch, v1, ch2, v2), "%s|%d:%d-%d:%d" % (book, ch, v1, ch2, v2)


def folder_dates(work_dir):
    """work/새벽예배-설교영상/YYYY-MM-DD-책-장-절-... 폴더 이름 → 본문 열쇠별 날짜 목록."""
    out = {}
    wd = Path(work_dir) if work_dir else None
    if not wd or not wd.is_dir():
        return out
    for d in wd.iterdir():
        if not d.is_dir():
            continue
        m = re.match(r"^(\d{4}-\d{2}-\d{2})-(.+)$", d.name)
        if not m:
            continue
        _, key = canon_passage(m.group(2))
        if key:
            out.setdefault(key, []).append(m.group(1))
    return out


def pick_date(dates, published):
    """폴더 날짜 후보 중 게시일(KST)과 가장 가까운 것. 없으면 게시일(KST)."""
    pub = published.date()
    if not dates:
        return pub
    best = None
    for s in dates:
        try:
            d = dt.date.fromisoformat(s)
        except ValueError:
            continue
        gap = abs((d - pub).days)
        if best is None or gap < best[0]:
            best = (gap, d)
    return best[1] if best else pub


def mmdd(d):
    return "%02d.%02d" % (d.month, d.day)


class Item(dict):
    pass


def classify(videos, fdates):
    """새벽예배 본편, 새벽예배 쇼츠, 웨스트민스터, BTL 쇼츠로 나눠 돌려준다."""
    mains, dshorts, west, btl = [], [], [], []
    for v in videos:
        title = re.sub(r"\s+", " ", v["title"]).strip()
        pub = v["published"]
        base = {"id": v["id"], "title": title, "published": pub, "desc": v["desc"] or ""}
        m = RE_MAIN.match(title)
        if m:
            passage, key = canon_passage(m.group(1))
            d = pick_date(fdates.get(key), pub)
            it = Item(base, passage=passage, date=d, theme=None, dur=v.get("dur"))
            mains.append(it)
            continue
        m = RE_DAWN_SHORT.match(title)
        if m:
            it = Item(base, theme=m.group(1).strip(), kind="새벽예배", dur=v.get("dur"))
            dshorts.append(it)
            continue
        m = RE_WEST.match(title)
        if m:
            topic, label = m.group(1).strip(), m.group(2).strip()
            n = None
            mm = RE_WEST_N.match(label)
            if mm:
                n = int(mm.group(1))
            elif "서론" in label:
                n = 0
            if n is not None:
                west.append(Item(base, topic=topic, label=label, n=n, date=pub.date()))
            continue
        if "BTL 바이블 타임라인" in title:
            is_short = v.get("rss_short") is True or (
                v.get("rss_short") is None and v.get("dur") is not None and v["dur"] <= 75)
            if is_short:
                btl.append(Item(base, kind="BTL", date=pub.date(), dur=v.get("dur")))
            continue

    # ---- 새벽예배: 본편 ↔ 쇼츠 짝짓기 (본편 설명글 안에 쇼츠 제목(주제)이 들어 있다)
    for main in mains:
        cands = []
        for s in dshorts:
            th = s["theme"].rstrip(" .。")
            if th and th in main["desc"]:
                cands.append((abs((s["published"] - main["published"]).total_seconds()), s))
        if cands:
            cands.sort(key=lambda x: x[0])
            main["theme"] = cands[0][1]["theme"]
    for s in dshorts:
        cands = []
        th = s["theme"].rstrip(" .。")
        for main in mains:
            if th and th in main["desc"]:
                cands.append((abs((s["published"] - main["published"]).total_seconds()), main))
        if cands:
            cands.sort(key=lambda x: x[0])
            main = cands[0][1]
            s["main"] = main
            s["date"] = main["date"]
            s["passage"] = main["passage"]
        else:
            s["date"] = s["published"].date()
            s["passage"] = None

    mains.sort(key=lambda x: (x["date"], x["published"]), reverse=True)
    west.sort(key=lambda x: x["n"])
    btl.sort(key=lambda x: x["published"], reverse=True)
    return mains, dshorts, west, btl


# ----------------------------------------------------------------------------- 썸네일
def ensure_thumb(ytdir, vid, prefix="", short=False):
    """assets/yt/{prefix}{id}.jpg — 없을 때만 받는다. 실패하면 None.

    세로 쇼츠(9:16)는 oardefault.jpg 가 1080×1920 세로 썸네일이다(maxresdefault 는 가로 1280×720).
    가로 영상은 maxresdefault(1280×720) → hqdefault 순으로 받는다.
    """
    path = ytdir / ("%s%s.jpg" % (prefix, vid))
    if path.is_file() and path.stat().st_size > 2000:
        return path
    names = ("oardefault", "maxresdefault", "hqdefault") if short else ("maxresdefault", "hqdefault")
    for name in names:
        url = "https://i.ytimg.com/vi/%s/%s.jpg" % (vid, name)
        try:
            data = _get(url, timeout=30)
        except urllib.error.HTTPError:
            continue
        except Exception:
            continue
        if len(data) > 2000 and data[:2] == b"\xff\xd8":
            path.write_bytes(data)
            time.sleep(0.12)
            return path
    return None


# ----------------------------------------------------------------------------- HTML 조각
def esc(s):
    return html.escape(s, quote=True)


def west_label_short(label):
    return label


def build_index_parts(mains, dshorts, west, btl):
    """index.html #dawn 안에 넣을 조각들."""
    out = {}
    if not mains:
        raise RuntimeError("새벽예배 본편을 하나도 찾지 못했습니다.")
    hero = mains[0]
    try:
        d = hero["date"]
        wd = WEEKDAYS[d.weekday()] + "요일"
        alt = "글로벌비전교회 새벽예배 — %d. %d. %d. %s, %s%s" % (
            d.year, d.month, d.day, wd, hero["passage"],
            (" 「%s」" % hero["theme"]) if hero.get("theme") else "")
        cap = "<b>최근 새벽예배</b> %s%s" % (esc(hero["passage"]),
                                         (" · " + esc(hero["theme"])) if hero.get("theme") else "")
        out["hero"] = ('<a class="dawn-hero" href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener">\n'
                       '        <img src="assets/yt/%s.jpg" alt="%s">\n'
                       '        <span class="dh-cap">%s</span>\n'
                       '      </a>') % (hero["id"], hero["id"], esc(alt), cap)
    except Exception:
        raise
    # 최근 새벽예배 6편 (히어로 다음 편부터)
    rows = []
    for m in mains[1:1 + DAWN_THUMBS]:
        alt = "새벽예배 %s%s" % (m["passage"], (" " + m["theme"]) if m.get("theme") else "")
        em = ("<em>%s</em>" % esc(m["theme"])) if m.get("theme") else ""
        rows.append('<a class="thumb" href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener">'
                    '<span class="th-im"><img src="assets/yt/%s.jpg" alt="%s" loading="lazy">'
                    '<i class="th-play"><svg><use href="#i-play"/></svg></i></span>'
                    '<span class="th-t"><b>%s</b>%s</span><span class="th-d">%s</span></a>'
                    % (m["id"], m["id"], esc(alt), esc(m["passage"]), em, mmdd(m["date"])))
    out["dawn_thumbs"] = rows

    # 웨스트민스터
    if west:
        shown = west[-WEST_SHOW:]
        wrows = []
        for w in shown:
            alt = "웨스트민스터 소요리문답 107문 — %s %s" % (w["topic"], w["label"])
            wrows.append('<a class="thumb" href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener">'
                         '<span class="th-im"><img src="assets/yt/%s.jpg" alt="%s" loading="lazy">'
                         '<i class="th-play"><svg><use href="#i-play"/></svg></i></span>'
                         '<span class="th-t"><b>%s</b><em>%s</em></span><span class="th-d">%s</span></a>'
                         % (w["id"], w["id"], esc(alt), esc(w["label"]), esc(w["topic"]), mmdd(w["date"])))
        out["west_thumbs"] = wrows
        has_intro = any(w["n"] == 0 for w in west)
        nums = sorted({w["n"] for w in west if w["n"] > 0})
        if nums:
            if nums[0] == 1 and nums[-1] == len(nums):
                rng = "제1문" if nums[-1] == 1 else "제1~%d문" % nums[-1]
            else:
                rng = "제%d~%d문" % (nums[0], nums[-1]) if len(nums) > 1 else "제%d문" % nums[0]
            note = ("서론 00 · " if has_intro else "") + rng + " 공개 — 매주 토요일 두 편씩"
        else:
            note = "서론 00 공개 — 매주 토요일 두 편씩"
        out["west_note"] = note
        # 다음 편 안내
        last = max(west, key=lambda w: w["n"])
        nxt = last["n"] + 1
        if nxt <= 107:
            nxt2 = nxt + 1
            if nxt2 <= 107:
                lab = "제%d·%d문" % (nxt, nxt2)
            else:
                lab = "제%d문" % nxt
            d = last["published"].date()
            ahead = (5 - d.weekday()) % 7
            if ahead == 0:
                ahead = 7
            nd = d + dt.timedelta(days=ahead)
            out["west_next"] = "다음 편 — %s · %d월 %d일 토요일 · 재생목록 ↗" % (lab, nd.month, nd.day)
        else:
            out["west_next"] = "107문 전편 공개 — 재생목록 ↗"

    # 쇼츠 8편 — 새벽예배 쇼츠 + BTL 쇼츠(안내) 가운데 최신 8편
    pool = list(dshorts) + list(btl)
    pool.sort(key=lambda s: s["published"], reverse=True)
    pool = pool[:SHORTS_SHOW]
    out["shorts"] = pool
    return out


def short_view(s):
    """쇼츠 하나에서 화면에 쓰는 값들."""
    if s.get("kind") == "BTL":
        full = re.split(r"\s*\|\s*", s["title"])[0].strip()
        disp = re.split(r"\s+[—–-]\s+", full)[0].strip() or full
        meta = "%s · BTL 홍보 쇼츠" % mmdd(s["date"])
    else:
        full = s["theme"]
        disp = full
        if s.get("passage"):
            meta = "%s · 새벽예배 · %s" % (mmdd(s["date"]), s["passage"])
        else:
            meta = "%s · 새벽예배" % mmdd(s["date"])
    return full, disp, meta


def build_short_card_index(s):
    full, disp, meta = short_view(s)
    return ('<a class="shcard" href="https://www.youtube.com/shorts/%s" target="_blank" rel="noopener" '
            'aria-label="쇼츠 — %s"><img src="assets/yt/s-%s.jpg" alt="쇼츠 — %s" loading="lazy">'
            '<i><svg><use href="#i-play"/></svg></i><span>%s</span></a>'
            % (s["id"], esc(disp), s["id"], esc(disp), esc(disp)))


def build_short_card_sub(s):
    full, disp, meta = short_view(s)
    return ('    <a class="sc" href="https://www.youtube.com/shorts/%s" data-yt="%s" data-title="%s" data-meta="%s">\n'
            '      <span class="sc-im"><img src="assets/yt/s-%s.jpg" alt="쇼츠 — %s" loading="lazy">'
            '<i class="sc-play"><svg viewBox="0 0 24 24"><path fill="currentColor" d="M7 4l14 8-14 8z"/></svg></i></span>\n'
            '      <span class="sc-tx"><b>%s</b><em>%s</em><span class="sc-go">▶ 누르면 여기서 재생</span></span>\n'
            '    </a>'
            % (s["id"], s["id"], esc(full), esc(meta), s["id"], esc(full), esc(full), esc(meta)))


def sub_once(seg, pattern, repl, flags=re.S, what=""):
    new, n = re.subn(pattern, lambda m: repl, seg, count=1, flags=flags)
    if n != 1:
        raise RuntimeError("자리를 찾지 못했습니다: %s" % what)
    return new


def render_index(text, parts):
    # --- 새벽예배 카드
    a = text.find('<div class="duo-card duo-dawn">')
    b = text.find('<div class="duo-card duo-yt">')
    if a < 0 or b < 0 or b < a:
        raise RuntimeError("index.html: duo-dawn/duo-yt 자리를 찾지 못했습니다.")
    seg = text[a:b]
    seg = sub_once(seg,
                   r'<a class="dawn-hero" href="[^"]*" target="_blank" rel="noopener">\s*<img src="[^"]*" alt="[^"]*">\s*<span class="dh-cap">.*?</span>\s*</a>',
                   parts["hero"], what="dawn-hero")
    thumbs = '<div class="vthumbs dawn-thumbs">\n' + \
             "\n".join("        " + r for r in parts["dawn_thumbs"]) + "\n      </div>"
    seg = sub_once(seg, r'<div class="vthumbs dawn-thumbs">.*?</div>', thumbs, what="dawn-thumbs")
    text = text[:a] + seg + text[b:]

    # --- 웨스트민스터 반쪽
    if "west_thumbs" in parts:
        a = text.find('<div class="mx-half mx-wm">')
        b = text.find('<!-- 2026-12-30 — #dawn 넷째 칸')
        if a < 0 or b < 0 or b < a:
            raise RuntimeError("index.html: mx-wm 자리를 찾지 못했습니다.")
        seg = text[a:b]
        wthumb = '<div class="vthumbs mx-thumbs">\n' + \
                 "\n".join("          " + r for r in parts["west_thumbs"]) + "\n        </div>"
        seg = sub_once(seg, r'<div class="vthumbs mx-thumbs">.*?</div>', wthumb, what="west-thumbs")
        seg = sub_once(seg, r'<p class="mx-note">.*?</p>',
                       '<p class="mx-note">%s</p>' % esc(parts["west_note"]), what="west-note")
        m = re.search(r'<a class="mx-go" href="[^"]*"[^>]*>.*?</a>', seg, re.S)
        if not m:
            raise RuntimeError("index.html: mx-go 자리를 찾지 못했습니다.")
        seg = seg[:m.start()] + ('<a class="mx-go" href="https://www.youtube.com/playlist?list=%s" '
                                 'target="_blank" rel="noopener">%s</a>' % (PLAYLIST_ID, esc(parts["west_next"]))) + seg[m.end():]
        text = text[:a] + seg + text[b:]

    # --- 쇼츠 카드
    a = text.find('<div class="duo-card duo-shorts">')
    b = text.find('<div class="snsban">')
    if a < 0 or b < 0 or b < a:
        raise RuntimeError("index.html: duo-shorts 자리를 찾지 못했습니다.")
    seg = text[a:b]
    strip = '<div class="shstrip" aria-label="최신 쇼츠">\n' + \
            "\n".join("        " + build_short_card_index(s) for s in parts["shorts"]) + "\n      </div>"
    seg = sub_once(seg, r'<div class="shstrip" aria-label="최신 쇼츠">.*?</div>', strip, what="shstrip")
    seg = re.sub(r'최신 쇼츠 \d+편', '최신 쇼츠 %d편' % len(parts["shorts"]), seg)
    text = text[:a] + seg + text[b:]
    return text


def render_shorts(text, parts):
    head = '<div class="sh-grid" id="shGrid">'
    a = text.find(head)
    if a < 0:
        raise RuntimeError("shorts.html: shGrid 자리를 찾지 못했습니다.")
    e = text.find('\n  </div>\n  <p class="sh-foot">', a)
    if e < 0:
        raise RuntimeError("shorts.html: shGrid 닫는 자리를 찾지 못했습니다.")
    cards = "\n".join(build_short_card_sub(s) for s in parts["shorts"])
    block = head + '\n' + cards + '\n  </div>'
    return text[:a] + block + text[e + len('\n  </div>'):]


# ----------------------------------------------------------------------------- git
def git(root, *args):
    return subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, text=True)


def push_changes(root, paths, message):
    r = git(root, "add", "--", *paths)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        return False
    if git(root, "diff", "--cached", "--quiet").returncode == 0:
        print("커밋할 변경이 없습니다.")
        return True
    r = git(root, "commit", "-m", message, "--", *paths)
    print((r.stdout or "").strip()[-500:])
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        return False
    r = git(root, "pull", "--rebase", "--autostash", "origin", "main")
    if r.returncode != 0:
        print((r.stderr or r.stdout)[-800:], file=sys.stderr)
        git(root, "rebase", "--abort")
        return False
    r = git(root, "push", "origin", "HEAD:main")
    if r.returncode != 0:
        print("push 실패: " + (r.stderr or r.stdout)[-500:], file=sys.stderr)
        return False
    print("푸시 완료:", (git(root, "log", "--oneline", "-1").stdout or "").strip())
    return True


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--work-dir", default=None,
                    help="새벽예배 제작 폴더(YYYY-MM-DD-…) — 기본 <root>/../새벽예배-설교영상")
    ap.add_argument("--token", action="append", default=[],
                    help="YouTube OAuth 토큰(json). 기본 private/yt-oauth-sermon.json")
    ap.add_argument("--check", action="store_true", help="바뀔 내용만 보여 주고 파일은 쓰지 않는다")
    ap.add_argument("--push", action="store_true", help="바뀐 파일만 커밋하고 origin main에 푸시")
    ap.add_argument("--message", default=None)
    args = ap.parse_args()

    root = Path(args.root).resolve()
    index_p, shorts_p = root / "index.html", root / "shorts.html"
    ytdir = root / "assets" / "yt"
    work_dir = Path(args.work_dir) if args.work_dir else (root.parent / "새벽예배-설교영상")
    tokens = args.token or [
        str(root.parent.parent / "private" / "yt-oauth-sermon.json"),  # /workspace/private/...
        str(root.parent / "private" / "yt-oauth-sermon.json"),
        "/workspace/private/yt-oauth-sermon.json",
    ]
    for p in (index_p, shorts_p):
        if not p.is_file():
            raise SystemExit("없는 파일: %s" % p)

    videos, src = load_videos(tokens)
    fdates = folder_dates(work_dir)
    mains, dshorts, west, btl = classify(videos, fdates)
    parts = build_index_parts(mains, dshorts, west, btl)
    pool = parts["shorts"]

    # 필요한 썸네일 — 하나라도 못 받으면 HTML은 건드리지 않는다
    ytdir.mkdir(parents=True, exist_ok=True)
    need = []
    for m in mains[:1 + DAWN_THUMBS]:
        need.append((m["id"], "", False))
    if "west_thumbs" in parts:
        for w in west[-WEST_SHOW:]:
            need.append((w["id"], "", False))
    for s in pool:
        need.append((s["id"], "s-", True))
    missing = []
    for vid, pre, *rest in need:
        if not ensure_thumb(ytdir, vid, pre, short=bool(rest and rest[0])):
            missing.append(pre + vid)
    if missing:
        raise SystemExit("썸네일을 받지 못한 영상: %s — HTML은 그대로 두었습니다." % ", ".join(missing))

    old_idx = index_p.read_text(encoding="utf-8")
    old_sh = shorts_p.read_text(encoding="utf-8")
    new_idx = render_index(old_idx, parts)
    new_sh = render_shorts(old_sh, parts)

    print("[자료원] %s · 공개 영상 %d편" % (src, len(videos)))
    print("[새벽예배] 히어로 %s %s %s / 최근 %d편 %s" % (
        mains[0]["id"], mains[0]["passage"], mmdd(mains[0]["date"]),
        min(len(mains) - 1, DAWN_THUMBS),
        ", ".join("%s(%s)" % (m["id"], mmdd(m["date"])) for m in mains[1:1 + DAWN_THUMBS])))
    if west:
        print("[웨스트민스터] %s / %s" % (" ".join("%s=%s" % (w["label"], w["id"]) for w in west[-WEST_SHOW:]),
                                        parts["west_note"]))
        print("               %s" % parts["west_next"])
    print("[쇼츠] " + " ".join("%s(%s)" % (short_view(s)[0][:14], s["id"]) for s in pool))

    changed = []
    if new_idx != old_idx:
        changed.append(index_p)
    if new_sh != old_sh:
        changed.append(shorts_p)

    if args.check:
        print("[check] 바뀌는 파일:", ", ".join(p.name for p in changed) or "없음")
        return 0
    if new_idx != old_idx:
        index_p.write_text(new_idx, encoding="utf-8")
    if new_sh != old_sh:
        shorts_p.write_text(new_sh, encoding="utf-8")
    print("[쓰기] " + (", ".join("%s 갱신" % p.name for p in changed) or "바뀐 것 없음"))

    if args.push:
        rel = [str(p.relative_to(root)) for p in changed] + ["assets/yt"]
        today = dt.datetime.now(KST).strftime("%Y-%m-%d")
        msg = args.message or ("홈페이지 새벽예배·쇼츠·웨스트민스터 최신화 (%s) — %s" %
                               (today, mains[0]["passage"]))
        ok = push_changes(root, rel, msg) if changed else True
        if not ok:
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
