"""관련 뉴스 자동 수집 (Google 뉴스 RSS).

- 한국어 · 영어 검색어 여러 개를 돌려 테슬라 FSD 관련 기사만 남긴다.
- 지역(국내 · 유럽 · 중국 · 일본 · 미국)과 '주요' 여부를 제목 키워드로 분류한다.
- 결과는 data/news.json 에 누적(최근 90일, 최대 200건)한다.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import hashlib
import json
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "news.json"
KST = dt.timezone(dt.timedelta(hours=9))

QUERIES = [
    # (검색어, 언어)
    ("테슬라 FSD 중국산", "ko"),
    ("테슬라 FSD 국토부", "ko"),
    ("FSD 특례 테슬라", "ko"),
    ("감독형 FSD", "ko"),
    ("테슬라 FSD", "ko"),
    ("DCAS 운전자제어보조 국토부", "ko"),
    ("Tesla FSD South Korea", "en"),
    ("Tesla Assisted Driving EU approval", "en"),
    ("TCMV Tesla vote", "en"),
    ("Tesla FSD China approval", "en"),
    ("Tesla FSD Japan approval", "en"),
    ("NHTSA Tesla FSD investigation", "en"),
]

LANG = {
    "ko": "hl=ko&gl=KR&ceid=KR:ko",
    "en": "hl=en-US&gl=US&ceid=US:en",
}

# 제목에 이 중 하나는 있어야 관련 기사로 본다
MUST = re.compile(r"(FSD|완전자율주행|감독형|Assisted Driving|Full Self[- ]Driving|DCAS|운전자제어보조|R171)", re.I)
# 테슬라 맥락 확인(DCAS 기사 등은 예외 허용)
TESLA = re.compile(r"(테슬라|Tesla|TSLA|FSD|DCAS|운전자제어보조|R171)", re.I)
# 노이즈(주가 단신, 광고성)
NOISE = re.compile(r"(주가|급등|급락|목표주가|종목|특징주|ETF|코인|\[쇼츠\]|쇼츠|Stock|Shares? (rise|fall|jump|drop)|price target|options|\bTSLA\b stock)", re.I)

REGION_RULES = [
    ("EU", re.compile(r"(EU|유럽|TCMV|RDW|네덜란드|독일|프랑스|스페인|이탈리아|Europe|European|Netherlands|Dutch|Germany|France|Spain|Italy|Brussels)", re.I)),
    ("CN", re.compile(r"(중국 (출시|배포|승인|당국)|중국서|中|China|Chinese|Beijing|Shanghai rollout)", re.I)),
    ("JP", re.compile(r"(일본|Japan|Japanese|MLIT)", re.I)),
    ("US", re.compile(r"(NHTSA|미국 도로교통|리콜|recall|investigation|probe)", re.I)),
]
KR_HINT = re.compile(r"(국토부|국토교통부|교통안전공단|특례|국내|한국|중국산|Korea|Korean|Seoul)", re.I)
KEY = re.compile(r"(국토부|국토교통부|교통안전공단|특례|재신청|보완|승인|허용|불허|반려|표결|가결|부결|TCMV|vote|approv|DCAS|R171|리콜|recall)", re.I)


def fetch(q: str, lang: str) -> list[dict]:
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}+when:30d&{LANG[lang]}"
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=25, headers={"User-Agent": "Mozilla/5.0 (daily-fsd news bot)"})
            if r.status_code == 200:
                break
        except requests.RequestException:
            pass
        time.sleep(3 * (attempt + 1))
    else:
        print(f"[skip] {q}", file=sys.stderr)
        return []
    try:
        root = ET.fromstring(r.content)
    except ET.ParseError:
        return []
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate")
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None else ""
        if src and title.endswith(" - " + src):
            title = title[: -len(" - " + src)].strip()
        try:
            when = email.utils.parsedate_to_datetime(pub).astimezone(KST) if pub else None
        except (TypeError, ValueError):
            when = None
        if not title or not link or when is None:
            continue
        items.append({"t": title, "u": link, "src": src, "at": when.isoformat(timespec="minutes"), "lang": lang})
    return items


def norm(t: str) -> str:
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|[\"'“”‘’…·,.!?:;|\-–—]", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


KR_STRONG = re.compile(r"(국토부|국토교통부|교통안전공단|특례|중국산|국내|South Korea|Korean|in Korea)", re.I)


def classify(item: dict) -> dict:
    t = item["t"]
    region = None
    if KR_STRONG.search(t) and not re.search(r"(EU 표결|EU vote|TCMV)", t, re.I):
        region = "KR"
    else:
        for code, rx in REGION_RULES:
            if rx.search(t):
                region = code
                break
    if region is None:
        region = "KR" if (item["lang"] == "ko" or KR_HINT.search(t)) else "GL"
    src = item.get("src", "")
    if src.startswith("http"):
        item["src"] = re.sub(r"^https?://(www\.)?", "", src).split("/")[0]
    item["region"] = region
    item["key"] = bool(KEY.search(t))
    item["id"] = hashlib.md5(norm(t).encode()).hexdigest()[:12]
    return item


def main() -> None:
    old = []
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8")).get("items", [])
        except json.JSONDecodeError:
            old = []
    seen = {}
    for it in old:
        seen[it["id"]] = it

    fresh = 0
    for q, lang in QUERIES:
        for it in fetch(q, lang):
            if not MUST.search(it["t"]) or not TESLA.search(it["t"]) or NOISE.search(it["t"]):
                continue
            it = classify(it)
            if it["id"] in seen:
                continue
            # 비슷한 제목(앞 18자 동일) 중복 제거
            head = norm(it["t"])[:18]
            if any(norm(o["t"])[:18] == head for o in seen.values()):
                continue
            seen[it["id"]] = it
            fresh += 1
        time.sleep(1.2)

    cutoff = dt.datetime.now(KST) - dt.timedelta(days=90)
    items = [i for i in seen.values() if dt.datetime.fromisoformat(i["at"]) >= cutoff]
    items.sort(key=lambda i: i["at"], reverse=True)
    items = items[:200]

    if not items and old:
        print("수집 결과가 비어 기존 파일 유지", file=sys.stderr)
        return
    OUT.write_text(json.dumps({
        "updated_at": dt.datetime.now(KST).isoformat(timespec="minutes"),
        "items": items,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"news: {len(items)}건 (새 기사 {fresh}건)")


if __name__ == "__main__":
    main()
