"""카카오톡 · 메신저 미리보기용 OG 이미지(1200×630)를 매일 새로 그린다."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets" / "fonts"
W, H = 1200, 630
BG = (11, 12, 14)
WHITE = (255, 255, 255)
DIM = (150, 153, 160)
LINE = (44, 48, 54)
RED = (227, 25, 55)


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Pretendard-{weight}.otf"), size)


def _grad(h: int, stops: list[tuple[float, tuple[int, int, int]]]) -> Image.Image:
    """세로 그라데이션 띠(1×h)를 만든다. stops: (위치 0~1, RGB)."""
    col = Image.new("RGB", (1, h))
    px = col.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0) / (p1 - p0) if p1 > p0 else 0
                px[0, y] = tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
                break
    return col


SILVER = [(0.0, (255, 255, 255)), (0.55, (201, 204, 210)), (1.0, (142, 147, 155))]
REDG = [(0.0, (255, 90, 107)), (1.0, (227, 25, 55))]


def _rich(im: Image.Image, x: float, y: int, parts: list[tuple[str, object]], f: ImageFont.FreeTypeFont) -> None:
    """한 줄을 조각별 색(단색 RGB 또는 그라데이션 stops)으로 그린다 — 홈페이지 제목 강조와 같은 톤."""
    d = ImageDraw.Draw(im)
    asc, desc = f.getmetrics()
    for text, paint in parts:
        w = d.textlength(text, font=f)
        if isinstance(paint, list):
            h = asc + desc
            mask = Image.new("L", (int(w) + 8, h + 8), 0)
            ImageDraw.Draw(mask).text((0, 0), text, font=f, fill=255)
            fill = _grad(h + 8, paint).resize(mask.size)
            im.paste(fill, (int(x), y), mask)
        else:
            d.text((x, y), text, font=f, fill=paint)
        x += w


def make_og(out: Path, ctx: dict) -> None:
    st, since, nxt = ctx["st"], ctx["since"], ctx["next_event"]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    # 배경: 소실점으로 모이는 차선(오른쪽)
    vx, vy = 960, 250
    for x2, col, wd in ((560, LINE, 2), (1360, LINE, 2)):
        d.line([(vx, vy), (x2, H)], fill=col, width=wd)
    for x2 in (820, 1100):
        # 점선 차선
        steps = 14
        for i in range(steps):
            if i % 2:
                continue
            t0, t1 = i / steps, (i + 1) / steps
            p0 = (vx + (x2 - vx) * t0, vy + (H - vy) * t0)
            p1 = (vx + (x2 - vx) * t1, vy + (H - vy) * t1)
            d.line([p0, p1], fill=(58, 62, 70), width=3)
    # 경로 하이라이트
    path = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(path)
    for i in range(60):
        t = i / 60
        y0 = vy + (H - vy) * t
        y1 = vy + (H - vy) * (t + 1 / 60)
        half0, half1 = 40 * t, 40 * (t + 1 / 60)
        pd.polygon([(vx - half0, y0), (vx + half0, y0), (vx + half1, y1), (vx - half1, y1)], fill=(91, 131, 255, int(20 + 90 * t)))
    im.paste(path, (0, 0), path)
    # 왼쪽을 어둡게 덮어 글자 가독성 확보
    fade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for x in range(W):
        a = 255 if x < 520 else max(0, int(255 * (1 - (x - 520) / 360)))
        fd.line([(x, 0), (x, H)], fill=BG + (a,))
    im.paste(fade, (0, 0), fade)
    d = ImageDraw.Draw(im)

    # 로고
    m = 64
    d.polygon([(m + 11, 64), (m + 22, 88), (m + 17, 88), (m + 11, 75), (m + 5, 88), (m, 88)], fill=WHITE)
    d.rounded_rectangle([m + 9.6, 80, m + 12.4, 88], radius=1.4, fill=RED)
    d.text((m + 34, 64), "D A I L Y   F S D", font=font("Bold", 20), fill=WHITE)

    # 제목
    ft = font("ExtraBold", 72)
    _rich(im, 64, 150, [("중국산 ", WHITE), ("테슬라", SILVER), (" FSD,", WHITE)], ft)
    _rich(im, 64, 238, [("한국은 ", WHITE), ("언제?", REDG)], ft)
    d = ImageDraw.Draw(im)

    # 상태 알약
    y = 356
    label = f"{st['status']['label']} · {st['status']['stage']}"
    f = font("SemiBold", 24)
    tw = d.textlength(label, font=f)
    d.rounded_rectangle([64, y, 64 + tw + 64, y + 50], radius=25, fill=(42, 14, 20), outline=(120, 28, 42), width=2)
    d.ellipse([86, y + 19, 98, y + 31], fill=RED)
    d.text((112, y + 10), label, font=f, fill=WHITE)

    # 숫자 3개
    y = 450
    cells = [(f"D+{since['applied']}", "특례 신청 이후"),
             (f"{st['fleet']['china_made_3y']:,}대", "대기 중인 중국산 3·Y")]
    if nxt:
        cells.append((f"D-{nxt['dday']}" if nxt["dday"] > 0 else "D-DAY", nxt.get("short") or nxt["t"]))
    x = 64
    for i, (big, cap) in enumerate(cells):
        col = (255, 90, 110) if (nxt and i == len(cells) - 1) else WHITE
        d.text((x, y), big, font=font("Bold", 46), fill=col)
        d.text((x, y + 60), cap, font=font("Regular", 20), fill=DIM)
        x += max(d.textlength(big, font=font("Bold", 46)), d.textlength(cap, font=font("Regular", 20))) + 56
        if i < len(cells) - 1:
            d.line([(x - 28, y + 6), (x - 28, y + 84)], fill=LINE, width=2)

    d.text((64, H - 46), f"매일 아침 업데이트 · {ctx['cfg']['site_url'].replace('https://', '')}", font=font("Regular", 19), fill=(120, 123, 130))
    im.save(out, "PNG")


def _wrap(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int, max_lines: int = 2) -> list[str]:
    """공백 기준으로 줄바꿈하고, 넘치면 마지막 줄을 말줄임."""
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and d.textlength(last + "…", font=f) > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    return lines


def make_brief_og(out: Path, b: dict, cfg: dict) -> None:
    """날짜별 브리핑 미리보기: 날짜 · 그날 제목 · 단계 · D+."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # 오른쪽 위 은은한 차선
    vx, vy = 1010, 120
    for x2 in (760, 1260):
        d.line([(vx, vy), (x2, H)], fill=(34, 37, 42), width=2)
    for x2 in (930, 1090):
        steps = 16
        for i in range(0, steps, 2):
            t0, t1 = i / steps, (i + 1) / steps
            d.line([(vx + (x2 - vx) * t0, vy + (H - vy) * t0), (vx + (x2 - vx) * t1, vy + (H - vy) * t1)], fill=(48, 52, 60), width=3)
    fade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for x in range(W):
        a = 255 if x < 620 else max(0, int(255 * (1 - (x - 620) / 320)))
        fd.line([(x, 0), (x, H)], fill=BG + (a,))
    im.paste(fade, (0, 0), fade)
    d = ImageDraw.Draw(im)

    m = 64
    d.polygon([(m + 11, 64), (m + 22, 88), (m + 17, 88), (m + 11, 75), (m + 5, 88), (m, 88)], fill=WHITE)
    d.rounded_rectangle([m + 9.6, 80, m + 12.4, 88], radius=1.4, fill=RED)
    d.text((m + 34, 64), "D A I L Y   F S D", font=font("Bold", 20), fill=WHITE)

    d.text((64, 140), f"{b['label']} 브리핑", font=font("SemiBold", 30), fill=(255, 90, 110))
    f = font("ExtraBold", 58)
    y = 192
    for line in _wrap(d, b["title"], f, 1060, 2):
        d.text((64, y), line, font=f, fill=WHITE)
        y += 76

    y = 410
    cells = [(f"D+{b['since']['applied']}", "특례 신청 이후"), (b["status"]["stage"], "현재 단계")]
    x = 64
    for i, (big, cap) in enumerate(cells):
        fb = font("Bold", 40)
        d.text((x, y), big, font=fb, fill=WHITE)
        d.text((x, y + 54), cap, font=font("Regular", 20), fill=DIM)
        x += max(d.textlength(big, font=fb), d.textlength(cap, font=font("Regular", 20))) + 56
        if i < len(cells) - 1:
            d.line([(x - 28, y + 6), (x - 28, y + 78)], fill=LINE, width=2)

    d.text((64, H - 52), f"중국산 테슬라 FSD 매일 트래커 · {cfg['site_url'].replace('https://', '')}", font=font("Regular", 19), fill=(120, 123, 130))
    im.save(out, "PNG")
