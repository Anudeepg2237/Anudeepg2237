"""Draws contrib.svg: the last year's contributions as a dark app window, matching the profile's
"aura" look (film-black header with a cursor lifting a window, dark window cards). One version for both themes.

Runs daily in GitHub Actions, stdlib only. README images can't load fonts, so text is drawn from
glyph outlines in glyphs.json (Schibsted Grotesk, OFL), which make.py generates.
Env: LOGIN (default Anudeepg2237). No token: it reads the public contribution page.
"""
import datetime, json, os, pathlib, re, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[1] / "contrib.svg"
# Aura palette: GitHub's darkest tones, no colour (user picked "aura farming" over a cinema and a gaming look)
AURA = dict(fg="#F0F6FC", muted="#8B949E", body="#010409", bar="#0D1117", line="#30363D",
            cells=("#161B22", "#2D333B", "#545D68", "#8B949E", "#F0F6FC"))
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TITLE, SUFFIX = "Contributions", " in the last year"
GRAIN = ('<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
         '<feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .07 0"/></filter>')


def controls(c, right, cy, s=12, gap=26, sw=2.5):
    """Minimise, maximise, close, ending at x=right."""
    x3 = right - s; x2 = x3 - gap; x1 = x2 - gap
    st = f'stroke="{c["muted"]}" stroke-width="{sw}" stroke-linecap="round" fill="none"'
    return (f'<path {st} d="M{x1} {cy}h{s}"/>'
            f'<rect {st} x="{x2}" y="{cy - s / 2}" width="{s}" height="{s}" rx="2"/>'
            f'<path {st} d="M{x3} {cy - s / 2}l{s} {s}M{x3 + s} {cy - s / 2}l{-s} {s}"/>')


def window(c, x, y, w, h, bar, sw, rx=12, clip="w"):
    return (f'<clipPath id="{clip}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
            f'<g clip-path="url(#{clip})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c["body"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{bar}" fill="{c["bar"]}"/></g>'
            f'<path stroke="{c["line"]}" stroke-width="{sw}" d="M{x} {y + bar}h{w}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{c["line"]}" stroke-width="{sw}"/>')


_glyphs = {}


def text(s, size, x, y, wght, fill, anchor="start"):
    if not _glyphs:
        _glyphs.update(json.loads((HERE / "glyphs.json").read_text(encoding="utf-8")))
    g = _glyphs[str(wght)]
    k = size / g["upem"]
    if anchor == "end":
        x -= sum(g["chars"][ch]["adv"] for ch in s) * k
    parts, cx = [], 0
    for ch in s:
        if g["chars"][ch]["d"]:
            parts.append(f'<path transform="translate({cx} 0)" d="{g["chars"][ch]["d"]}"/>')
        cx += g["chars"][ch]["adv"]
    return f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(parts)}</g>'


def calendar(login):
    """Reads the public contribution page, the same one visitors see.
    The Action's built-in token can't see private-repo contributions (it read 182 when the profile showed 194)."""
    req = urllib.request.Request(f"https://github.com/users/{login}/contributions",
                                 headers={"User-Agent": "profile-contrib-graph"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    days = sorted((m["date"], LEVELS[int(m["lvl"])]) for m in re.finditer(
        r'data-date="(?P<date>\d{4}-\d\d-\d\d)"[^>]*data-level="(?P<lvl>[0-4])"', html))
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", re.sub(r"\s+", " ", html))
    if len(days) < 300 or not total:
        raise SystemExit(f"contribution page changed: {len(days)} days, total found: {bool(total)}")
    weeks = []
    for date, level in days:  # weeks start on Sunday, like GitHub's grid
        if not weeks or datetime.date.fromisoformat(date).weekday() == 6:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append({"date": date, "contributionLevel": level})
    return {"totalContributions": int(total[1].replace(",", "")), "weeks": weeks}


def draw(cal, c=AURA):
    weeks, total = cal["weeks"], cal["totalContributions"]
    x, y, w, bar, pad = 4, 4, 1192, 54, 40
    pitch = (w - 2 * pad) / len(weeks)
    cell = pitch - 4
    top = y + bar + 52                     # grid top; month labels sit above it
    h = top - y + 7 * pitch - 4 + 36
    body = [window(c, x, y, w, h, bar, 2),
            text(TITLE, 23, x + 22, y + 36, 700, c["fg"]),
            text(f"{total:,}{SUFFIX}", 17, x + w - 22 - 59 - 24, y + 35, 500, c["muted"], "end"),
            controls(c, x + w - 22, y + bar / 2, s=11, gap=24, sw=2)]
    last_label = -9
    for i, week in enumerate(weeks):
        cx = x + pad + i * pitch
        for day in week["contributionDays"]:
            d = datetime.date.fromisoformat(day["date"])
            row = (d.weekday() + 1) % 7    # GitHub weeks start on Sunday
            body.append(f'<rect x="{cx:.1f}" y="{top + row * pitch:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                        f'rx="3" fill="{c["cells"][LEVELS.index(day["contributionLevel"])]}"/>')
            if d.day == 1 and i - last_label >= 3 and i < len(weeks) - 2:
                body.append(text(MONTHS[d.month - 1], 15, cx, top - 14, 500, c["muted"]))
                last_label = i
    H = round(y + h + 4)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {H}" width="1200" height="{H}" '
            f'role="img" aria-label="{total} contributions in the last year">\n{"".join(body)}\n</svg>\n')


if __name__ == "__main__":
    cal = calendar(os.environ.get("LOGIN", "Anudeepg2237"))
    assert cal["weeks"] and all(len(wk["contributionDays"]) <= 7 for wk in cal["weeks"])
    OUT.write_text(draw(cal), encoding="utf-8")
    print(f"wrote {OUT.name}: {cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
