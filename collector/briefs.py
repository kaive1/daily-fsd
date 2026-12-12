"""날짜별 브리핑 페이지(/brief/YYYY-MM-DD/)와 목록(/brief/).

빌드할 때마다 오늘 날짜의 스냅숏을 data/briefs/ 에 덮어쓰고(하루 동안 뉴스가 쌓이므로),
지난 날짜 스냅숏은 그대로 둔 채 현재 템플릿으로 모든 페이지를 다시 그린다.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEFS = ROOT / "data" / "briefs"
WD = ["월", "화", "수", "목", "금", "토", "일"]


def _day(s: str) -> dt.date:
    y, m, d = (int(x) for x in s.split("-")[:3])
    return dt.date(y, m, d)


def snapshot(ctx: dict) -> dict:
    """오늘(빌드 기준일) 브리핑 스냅숏."""
    st, today = ctx["st"], ctx["today"]
    iso = today.isoformat()
    t = st["today"]
    news_today = [n for n in ctx["news"] if n["at"][:10] == iso]
    news_today.sort(key=lambda n: (not n["key"], n["at"]), reverse=False)
    if t.get("date") == iso:
        title, body, move, srcs = t["title"], t["body"], t.get("move", "same"), t.get("srcs", [])
        fresh = True
    else:
        title = f"{st['status']['stage']} 단계 유지 · 새 기사 {len(news_today)}건"
        body = (f"{ctx['fmt_day'](st['analysis_date'])} 분석 이후 심사 단계에 공개된 변화는 없습니다. "
                "아래에 이날 나온 기사를 모았습니다.")
        move, srcs, fresh = "same", [], False
    log = next((c for c in st["changelog"] if c["d"] == iso), None)
    pa = st["paths"][0]
    upcoming = []
    for u in ctx["upcoming"][:4]:
        upcoming.append({k: u.get(k) for k in ("d", "from", "to", "w", "when", "kind", "kind_label", "t", "short", "path", "hl")})
    return {
        "date": iso,
        "fresh": fresh,
        "title": title,
        "body": body,
        "move": move,
        "srcs": [{"pub": st["sources"][i]["pub"], "u": st["sources"][i]["u"], "d": st["sources"][i].get("d", "")}
                 for i in srcs if i in st["sources"]],
        "log": log["items"] if log else [],
        "status": st["status"],
        "anchors": st["anchors"],
        "fleet": st["fleet"]["china_made_3y"],
        "stages": [{"t": s["t"], "s": s["s"]} for s in pa["stages"]],
        "est": {"head": ctx["head"]["l"], "hp": ctx["head"]["p"], "in2027": ctx["in2027"],
                "buckets": [{"l": b["l"], "p": b["p"], "k": b["k"]} for b in ctx["est"]["buckets"]],
                "headline": ctx["est"]["headline"]},
        "upcoming": upcoming,
        "news": [{"t": n["t"], "u": n["u"], "src": n["src"], "key": n["key"], "rl": n["rl"], "region": n["region"],
                  "hm": n["at"][11:16]} for n in news_today[:20]],
        "news_n": len(news_today),
    }


def build(ctx: dict, env, site: Path) -> list[dict]:
    BRIEFS.mkdir(parents=True, exist_ok=True)
    snap = snapshot(ctx)
    (BRIEFS / f"{snap['date']}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")

    snaps = []
    for p in sorted(BRIEFS.glob("*.json")):
        try:
            snaps.append(json.loads(p.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    snaps.sort(key=lambda s: s["date"])
    hist = {h["d"]: h for h in ctx["hist"]}

    tpl = env.get_template("brief.html.j2")
    for i, s in enumerate(snaps):
        d = _day(s["date"])
        s["label"] = f"{d.month}월 {d.day}일({WD[d.weekday()]})"
        s["short"] = f"{d.month}.{d.day}"
        s["since"] = {k: (d - _day(v)).days for k, v in s["anchors"].items() if v}
        for u in s["upcoming"]:
            start = u.get("d") or u.get("from")
            u["dday"] = (_day(start) - d).days if start else None
        # 전날 대비 예상 변화
        h, prev = hist.get(s["date"]), None
        if i > 0:
            prev = hist.get(snaps[i - 1]["date"])
        delta = None
        if h and prev:
            delta = {"head_changed": h["head"] != prev["head"], "in2027": h["in2027"] - prev["in2027"],
                     "hp": h["hp"] - prev["hp"]}
        s["delta"] = delta
        s["prev"] = snaps[i - 1]["date"] if i > 0 else None
        s["next"] = snaps[i + 1]["date"] if i + 1 < len(snaps) else None
        s["is_today"] = s["date"] == ctx["today"].isoformat()

    for s in snaps:
        out = site / "brief" / s["date"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(tpl.render(**ctx, b=s), encoding="utf-8")
        og = out / "og.png"
        if s["is_today"] or not og.exists():
            try:
                from og import make_brief_og
                make_brief_og(og, s, ctx["cfg"])
            except Exception as e:  # 미리보기 이미지는 실패해도 계속
                print(f"brief og skip {s['date']}: {e}")

    (site / "brief").mkdir(parents=True, exist_ok=True)
    (site / "brief" / "index.html").write_text(
        env.get_template("briefs.html.j2").render(**ctx, briefs=list(reversed(snaps))), encoding="utf-8")
    return snaps
