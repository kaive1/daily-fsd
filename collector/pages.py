"""가이드 · 소개 · 문의 페이지.

content/guides/*.html, content/pages/*.html 은 Jinja 조각이라 트래커 데이터(단계 · 확률 등)를
그대로 끼워 넣을 수 있다. 매일 빌드할 때 최신 숫자로 다시 그려진다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"

PAGES = [
    {"slug": "about", "title": "소개", "h1": "Daily FSD 소개",
     "desc": "Daily FSD(teslawhen.com)가 무엇을, 왜, 어떻게 기록하는지와 운영 원칙을 소개합니다."},
    {"slug": "contact", "title": "문의", "h1": "문의",
     "desc": "Daily FSD 정정 요청 · 제보 · 제휴 문의 방법을 안내합니다."},
]


def _text_len(html: str) -> int:
    return len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html)))


def build(ctx: dict, env, site: Path) -> list[dict]:
    guides = json.loads((CONTENT / "guides.json").read_text(encoding="utf-8"))
    srcmap = ctx["srcmap"]
    out: list[dict] = []

    for g in guides:
        raw = (CONTENT / "guides" / f"{g['slug']}.html").read_text(encoding="utf-8")
        g["body"] = env.from_string(raw).render(**ctx)
        g["minutes"] = max(2, round(_text_len(g["body"]) / 550))
        refs = []
        for sid in g.get("srcs", []):
            s = srcmap.get(sid)
            if s:
                refs.append({"t": s.get("t", ""), "pub": s.get("pub", ""), "d": s.get("d", ""), "u": s.get("u", "")})
        refs += g.get("ext", [])
        g["refs"] = refs
        g["url"] = f"/guide/{g['slug']}/"

    for g in guides:
        g["related"] = [r for r in guides if r["slug"] != g["slug"]][:4]
        d = site / "guide" / g["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(env.get_template("guide.html.j2").render(g=g, guides=guides, **ctx), encoding="utf-8")
        out.append({"loc": g["url"], "pri": "0.7"})

    # 주간 정리
    weekly = json.loads((CONTENT / "weekly.json").read_text(encoding="utf-8"))
    weekly.sort(key=lambda w: w["start"], reverse=True)
    for w in weekly:
        raw = (CONTENT / "weekly" / f"{w['slug']}.html").read_text(encoding="utf-8")
        w["body"] = env.from_string(raw).render(**ctx)
        w["minutes"] = max(2, round(_text_len(w["body"]) / 550))
        w["refs"] = [{"t": srcmap[s].get("t", ""), "pub": srcmap[s].get("pub", ""), "d": srcmap[s].get("d", ""), "u": srcmap[s].get("u", "")} for s in w.get("srcs", []) if s in srcmap]
        w["url"] = f"/weekly/{w['slug']}/"
        w["cat"] = "주간 정리"
        w["published"] = w["end"]
        w["sec_name"], w["sec_url"] = "주간 정리", "/weekly/"
    for i, w in enumerate(weekly):
        w["related"] = [x for x in weekly if x is not w][:2] + [r for r in guides if r["slug"] in ("timeline", "exemption-process")]
        d = site / "weekly" / w["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(env.get_template("guide.html.j2").render(g=w, guides=guides, **ctx), encoding="utf-8")
        out.append({"loc": w["url"], "pri": "0.6"})
    (site / "weekly").mkdir(exist_ok=True)
    (site / "weekly" / "index.html").write_text(env.get_template("weekly.html.j2").render(weekly=weekly, guides=guides, **ctx), encoding="utf-8")
    out.append({"loc": "/weekly/", "pri": "0.7"})
    ctx["weekly"] = weekly

    (site / "guide").mkdir(exist_ok=True)
    (site / "guide" / "index.html").write_text(env.get_template("guides.html.j2").render(guides=guides, **ctx), encoding="utf-8")
    out.append({"loc": "/guide/", "pri": "0.8"})

    for p in PAGES:
        raw = (CONTENT / "pages" / f"{p['slug']}.html").read_text(encoding="utf-8")
        p = dict(p, body=env.from_string(raw).render(**ctx), url=f"/{p['slug']}/")
        d = site / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(env.get_template("page.html.j2").render(p=p, guides=guides, **ctx), encoding="utf-8")
        out.append({"loc": p["url"], "pri": "0.4"})

    ctx["guides"] = guides
    return out
