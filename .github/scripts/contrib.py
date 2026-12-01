"""Draws contrib-light.svg and contrib-dark.svg: the last year's contributions as an app window,
in the same style as the profile cards. The README shows the one matching the visitor's GitHub theme.

Runs daily in GitHub Actions, stdlib only. README images can't load fonts, so text is drawn from
glyph outlines in glyphs.json (Schibsted Grotesk, OFL), which make.py generates.
Env: GITHUB_TOKEN (required), LOGIN (default Anudeepg2237).
"""
import datetime, json, os, pathlib, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT_DIR = HERE.parents[1]
# GitHub's own light/dark UI colours, so the windows sit in the page like native boxes.
THEMES = {
    "light": dict(fg="#1F2328", muted="#59636E", body="#FFFFFF", bar="#F6F8FA", back="#EAEEF2", line="#D1D9E0",
                  cells=("#EFF2F5", "#D1D9E0", "#9198A1", "#59636E", "#1F2328")),
    "dark": dict(fg="#F0F6FC", muted="#9198A1", body="#151B23", bar="#212830", back="#262C36", line="#3D444D",
                 cells=("#212830", "#3D444D", "#656C76", "#9198A1", "#F0F6FC")),
}
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TITLE, SUFFIX = "Contributions", " in the last year"


def controls(c, right, cy, s=12, gap=26, sw=2.5):
    """Minimise, maximise, close, ending at x=right."""
    x3 = right - s; x2 = x3 - gap; x1 = x2 - gap
    st = f'stroke="{c["muted"]}" stroke-width="{sw}" stroke-linecap="round" fill="none"'
    return (f'<path {st} d="M{x1} {cy}h{s}"/>'
            f'<rect {st} x="{x2}" y="{cy - s / 2}" width="{s}" height="{s}" rx="2"/>'
            f'<path {st} d="M{x3} {cy - s / 2}l{s} {s}M{x3 + s} {cy - s / 2}l{-s} {s}"/>')


def window(c, x, y, w, h, bar, sw, rx=12, clip="w", fill=None, bar_fill=None):
    return (f'<clipPath id="{clip}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
            f'<g clip-path="url(#{clip})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill or c["body"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{bar}" fill="{bar_fill or c["bar"]}"/></g>'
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


def calendar(login, token):
    q = ("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{"
         "totalContributions weeks{contributionDays{date contributionLevel}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"l": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-contrib-graph"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(cal, c):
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
    cal = calendar(os.environ.get("LOGIN", "Anudeepg2237"), os.environ["GITHUB_TOKEN"])
    assert cal["weeks"] and all(len(wk["contributionDays"]) <= 7 for wk in cal["weeks"])
    for name, colours in THEMES.items():
        (OUT_DIR / f"contrib-{name}.svg").write_text(draw(cal, colours), encoding="utf-8")
    print(f"wrote contrib-light.svg + contrib-dark.svg: {cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
