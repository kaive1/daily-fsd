"""data/*.json → site/ (정적 HTML · JSON · RSS · 사이트맵 · OG 이미지).

검색엔진과 카카오톡 미리보기가 자바스크립트 없이도 내용을 읽을 수 있도록
본문 전체를 서버에서 미리 그린다. 화면의 날짜 카운터는 app.js 가 다시 계산한다.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SITE = ROOT / "site"
KST = dt.timezone(dt.timedelta(hours=9))
WD = ["월", "화", "수", "목", "금", "토", "일"]
REGION_LABEL = {"KR": "국내", "EU": "유럽", "CN": "중국", "JP": "일본", "US": "미국", "GL": "해외"}
PATH_LABEL = {"A": "특례", "B": "DCAS", "C": "해외", "D": "미국산"}
KIND_LABEL = {"fixed": "확정", "planned": "예정", "est": "전망"}
CUR_YEAR = dt.datetime.now(KST).year
MOVE_LABEL = {"same": "예상 변동 없음", "earlier": "예상 앞당겨짐", "later": "예상 늦춰짐", "start": "첫 공개"}


def load(name: str, default):
    p = DATA / name
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def parse_day(s: str | None) -> dt.date | None:
    if not s:
        return None
    parts = s.split("-")
    if len(parts) == 3:
        return dt.date(int(parts[0]), int(parts[1]), int(parts[2]))
    return None


def fmt_day(s: str | None, year: bool = False) -> str:
    """'2026-12-15' → '12.15 (화)', '2026-11' → '2026.11'"""
    if not s:
        return ""
    d = parse_day(s)
    if d is None:
        y, m = s.split("-")[:2]
        return f"{y}.{int(m):02d}"
    base = f"{d.year}.{d.month:02d}.{d.day:02d}" if (year or d.year != CUR_YEAR) else f"{d.month:02d}.{d.day:02d}"
    return f"{base} ({WD[d.weekday()]})"


def short_day(s: str | None) -> str:
    d = parse_day(s)
    if d is None:
        return fmt_day(s)
    return f"{d.year % 100:02d}.{d.month:02d}.{d.day:02d}"


def main() -> None:
    now = dt.datetime.now(KST)
    if len(sys.argv) > 1:  # 테스트용 기준일: build.py 2026-12-12
        now = dt.datetime.fromisoformat(sys.argv[1]).replace(hour=now.hour, minute=now.minute, tzinfo=KST)
    today = now.date()
    global CUR_YEAR
    CUR_YEAR = today.year

    cfg = load("config.json", {})
    st = load("state.json", {})
    news = load("news.json", {"items": []})
    hist = load("history.json", [])
    srcmap = st.get("sources", {})

    # ── 예상 분포 기록(하루 1건) ─────────────────────────────
    est = st["estimate"]
    buckets = est["buckets"]
    total = sum(b["p"] for b in buckets)
    if total != 100:
        raise SystemExit(f"estimate 합계가 100이 아닙니다: {total}")
    in2027 = sum(b["p"] for b in buckets if b["k"].startswith("2027"))
    head = next(b for b in buckets if b["k"] == est["headline"])
    if head["p"] != max(b["p"] for b in buckets):
        raise SystemExit("headline 구간이 최대 확률 구간이 아닙니다")
    cum, median = 0, None
    for b in buckets:
        cum += b["p"]
        if median is None and cum >= 50:
            median = b
    snap = {"d": today.isoformat(), "head": est["headline"], "hp": head["p"], "in2027": in2027,
            "p": {b["k"]: b["p"] for b in buckets}}
    hist = [h for h in hist if h["d"] != snap["d"]] + [snap]
    hist.sort(key=lambda h: h["d"])
    (DATA / "history.json").write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")

    # ── 날짜 계산 ───────────────────────────────────────
    anchors = {k: parse_day(v) for k, v in st["anchors"].items()}
    since = {k: (today - v).days for k, v in anchors.items() if v}

    upcoming = []
    for it in st["timeline"]["upcoming"]:
        it = dict(it)
        start = parse_day(it.get("d") or it.get("from"))
        end = parse_day(it.get("to")) or start
        if end and end < today and it["kind"] != "est":
            continue  # 지나간 확정 일정은 '지나온 길'로 옮겨야 함(분석 갱신 시)
        it["start"] = start.isoformat() if start else ""
        it["dday"] = (start - today).days if start else None
        it["when"] = it.get("w") or fmt_day(it.get("d"))
        it["kind_label"] = KIND_LABEL[it["kind"]]
        upcoming.append(it)
    upcoming.sort(key=lambda i: i["start"])
    next_event = next((i for i in upcoming if i["kind"] != "est" and i["dday"] is not None and i["dday"] >= 0), None)

    past = sorted(st["timeline"]["past"], key=lambda i: i["d"], reverse=True)
    for p in past:
        p["when"] = fmt_day(p["d"], year=True)

    # ── 경로 ────────────────────────────────────────────
    for p in st["paths"]:
        stg = p["stages"]
        p["done"] = sum(1 for s in stg if s["s"] == "done")
        p["total"] = len(stg)
        cur = next((s for s in stg if s["s"] == "now"), None)
        p["current"] = cur["t"] if cur else ""
        for s in stg:
            s["when"] = fmt_day(s["d"], year=True) if s.get("d") else ""

    # ── 쟁점 저울 ────────────────────────────────────────
    pos = [f for f in st["factors"] if f["side"] == "pos"]
    neg = [f for f in st["factors"] if f["side"] == "neg"]
    pos.sort(key=lambda f: -f["w"])
    neg.sort(key=lambda f: -f["w"])
    pw, nw = sum(f["w"] for f in pos), sum(f["w"] for f in neg)
    balance = {"pos": pw, "neg": nw, "pos_pct": round(pw / (pw + nw) * 100) if pw + nw else 50}

    # ── EU 표결 ─────────────────────────────────────────
    eu = st["eu_vote"]
    eu_pop = sum(c["pop"] for c in eu["countries"])
    for c in eu["countries"]:
        c["share"] = round(c["pop"] / eu_pop * 100, 1)
    yes_now = [c for c in eu["countries"] if c["st"] in ("approved", "declared", "support")]
    eu["yes_n"] = len(yes_now)
    eu["yes_pop"] = round(sum(c["pop"] for c in yes_now) / eu_pop * 100, 1)
    eu["need_n"] = max(0, 15 - eu["yes_n"])
    eu["need_pop"] = round(max(0.0, 65 - eu["yes_pop"]), 1)
    eu["passes"] = eu["yes_n"] >= 15 and eu["yes_pop"] >= 65
    eu["dday"] = (parse_day(eu["meeting"]) - today).days

    # ── 뉴스 ────────────────────────────────────────────
    items = news.get("items", [])
    for n in items:
        at = dt.datetime.fromisoformat(n["at"])
        n["md"] = f"{at.month:02d}.{at.day:02d}"
        n["rl"] = REGION_LABEL.get(n["region"], "해외")
        n["age_h"] = round((now - at).total_seconds() / 3600, 1)
    news_new24 = sum(1 for n in items if n["age_h"] <= 24)
    news_key7 = sum(1 for n in items if n["key"] and n["age_h"] <= 24 * 7)

    # ── 출처 목록(본문에 쓰인 것만, 날짜순) ─────────────────────
    used = []
    for k, v in srcmap.items():
        v = dict(v)
        v["id"] = k
        v["md"] = short_day(v.get("d"))
        used.append(v)
    used.sort(key=lambda v: v.get("d", ""), reverse=True)

    ctx = {
        "cfg": cfg,
        "st": st,
        "now": now,
        "today": today,
        "today_label": f"{today.month}.{today.day}",
        "today_wd": WD[today.weekday()],
        "updated_label": f"{now.month}.{now.day} {now:%H:%M}",
        "analysis_label": fmt_day(st["analysis_date"]),
        "since": since,
        "upcoming": upcoming,
        "next_event": next_event,
        "past": past,
        "pos": pos,
        "neg": neg,
        "balance": balance,
        "eu": eu,
        "est": est,
        "head": head,
        "median": median,
        "in2027": in2027,
        "hist": hist,
        "news": items,
        "news_new24": news_new24,
        "news_key7": news_key7,
        "sources": used,
        "srcmap": srcmap,
        "PATH_LABEL": PATH_LABEL,
        "MOVE_LABEL": MOVE_LABEL,
        "fmt_day": fmt_day,
        "short_day": short_day,
        "version": now.strftime("%Y%m%d%H%M"),
    }

    faq_ld = [{"@type": "Question", "name": "중국산 테슬라 FSD는 한국에서 언제 쓸 수 있나요?",
               "acceptedAnswer": {"@type": "Answer", "text":
                   f"공식 일정은 없습니다. {ctx['analysis_label']} 분석 기준 가장 유력한 시점은 {head['l']}({head['p']}%)이고, "
                   f"2027년 안에 허용될 확률은 약 {in2027}%로 추정합니다. 현재 단계는 {st['status']['stage']}입니다."}}]
    faq_ld += [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in st["faq"]]
    ctx["ld"] = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": "Daily FSD", "url": cfg["site_url"] + "/", "inLanguage": "ko-KR",
         "description": "중국산 테슬라 감독형 FSD 국내 허용 트래커"},
        {"@type": "FAQPage", "mainEntity": faq_ld},
    ]}, ensure_ascii=False).replace("</", "<\\/")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html", "xml", "j2"]),
                      trim_blocks=True, lstrip_blocks=True)
    env.filters["comma"] = lambda v: f"{v:,}"
    env.filters["rfc822"] = lambda d: dt.datetime.fromisoformat(d).replace(hour=7, tzinfo=KST).strftime("%a, %d %b %Y %H:%M:%S +0900")
    env.filters["tojson_safe"] = lambda v: json.dumps(v, ensure_ascii=False).replace("</", "<\\/")

    (SITE / "data").mkdir(parents=True, exist_ok=True)

    # 날짜별 브리핑 페이지(홈보다 먼저 만들어 최근 목록을 홈에 넘김)
    import briefs
    snaps = briefs.build(ctx, env, SITE)
    (SITE / "privacy").mkdir(exist_ok=True)
    (SITE / "privacy" / "index.html").write_text(env.get_template("privacy.html.j2").render(**ctx), encoding="utf-8")
    ctx["briefs_recent"] = list(reversed(snaps))[:6]
    ctx["brief_count"] = len(snaps)
    ctx["briefs_all"] = list(reversed(snaps))

    # 가이드 · 소개 · 문의(홈보다 먼저 만들어 가이드 목록을 홈에 넘김)
    import pages
    extra_urls = pages.build(ctx, env, SITE)

    (SITE / "index.html").write_text(env.get_template("index.html.j2").render(**ctx), encoding="utf-8")

    # 화면 스크립트용 데이터
    payload = {
        "built": now.isoformat(timespec="minutes"),
        "anchors": st["anchors"],
        "update_times": cfg.get("update_times", []),
        "eu": {"countries": eu["countries"], "meeting": eu["meeting"]},
        "estimate": {"buckets": buckets, "headline": est["headline"], "hw3": est["hw3"]},
        "history": hist,
    }
    (SITE / "data" / "fsd.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    # RSS · 사이트맵
    (SITE / "feed.xml").write_text(env.get_template("feed.xml.j2").render(**ctx), encoding="utf-8")
    base = html.escape(cfg["site_url"])
    urls = [f'  <url><loc>{base}/</loc><lastmod>{today.isoformat()}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>',
            f'  <url><loc>{base}/brief/</loc><lastmod>{today.isoformat()}</lastmod><changefreq>daily</changefreq><priority>0.8</priority></url>']
    urls.append(f'  <url><loc>{base}/privacy/</loc><priority>0.2</priority></url>')
    urls += [f'  <url><loc>{base}{u["loc"]}</loc><lastmod>{today.isoformat()}</lastmod><priority>{u["pri"]}</priority></url>' for u in extra_urls]
    urls += [f'  <url><loc>{base}/brief/{b["date"]}/</loc><lastmod>{b["date"]}</lastmod><priority>0.6</priority></url>' for b in snaps]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")

    try:
        from og import make_og
        make_og(SITE / "og.png", ctx)
    except Exception as e:  # OG 이미지는 실패해도 사이트는 배포
        print(f"og skip: {e}", file=sys.stderr)

    print(f"built {today} · 뉴스 {len(items)}건 · 기록 {len(hist)}일 · 브리핑 {len(snaps)}건")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main()
