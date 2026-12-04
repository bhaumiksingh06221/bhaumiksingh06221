#!/usr/bin/env python3
"""Generate GitHub Contribution Activity and Top Languages SVGs."""

import datetime
import json
import math
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USER", "bhaumiksingh06221")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "C#": "#178600",
    "C++": "#f34b7d",
    "C": "#555555",
    "Dart": "#00B4AB",
    "Java": "#b07219",
    "Kotlin": "#A97BFF",
    "Shell": "#89e051",
    "Jupyter Notebook": "#DA5B0B",
}
FALLBACK_COLORS = ["#8b5cf6", "#ec4899", "#f59e0b", "#10b981", "#3b82f6", "#06b6d4"]


def fetch_json(url: str):
    headers = {"User-Agent": "github-activity-svg-generator"}
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_contributions_last_31_days(username: str):
    data = fetch_json(f"https://github-contributions-api.jogruber.de/v4/{username}?y=last")
    contribs = data.get("contributions", [])
    today = datetime.date.today().isoformat()
    filtered = [c for c in contribs if c.get("date", "") <= today]
    last_31 = filtered[-31:] if len(filtered) >= 31 else filtered
    return [(c["date"][-2:].lstrip("0") or "0", int(c["count"])) for c in last_31]


def get_languages(username: str):
    repos = fetch_json(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    by_repo = {}
    by_bytes = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        primary = repo.get("language")
        if primary:
            by_repo[primary] = by_repo.get(primary, 0) + 1
        lang_url = repo.get("languages_url")
        if lang_url:
            try:
                lang_map = fetch_json(lang_url)
                for k, v in lang_map.items():
                    by_bytes[k] = by_bytes.get(k, 0) + v
            except Exception:
                pass
    return by_bytes, by_repo


def catmull_rom_path(points):
    if len(points) < 2:
        return ""
    d = [f"M {points[0][0]:.2f},{points[0][1]:.2f}"]
    for i in range(len(points) - 1):
        p0 = points[max(i - 1, 0)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(i + 2, len(points) - 1)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d.append(f"C {cp1x:.2f},{cp1y:.2f} {cp2x:.2f},{cp2y:.2f} {p2[0]:.2f},{p2[1]:.2f}")
    return " ".join(d)


def render_activity_svg(days):
    w, h = 850, 290
    pad_l, pad_r, pad_t, pad_b = 65, 35, 72, 48
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    total = sum(c for _, c in days)
    max_c = max([c for _, c in days] + [5])
    step_y = max(1, math.ceil(max_c / 4))
    y_max = step_y * 4

    pts = []
    n = max(len(days) - 1, 1)
    for idx, (_, val) in enumerate(days):
        x = pad_l + (idx / n) * plot_w
        y = pad_t + plot_h - (val / y_max) * plot_h
        pts.append((x, y))

    line_d = catmull_rom_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.2f},{pad_t + plot_h:.2f} L {pts[0][0]:.2f},{pad_t + plot_h:.2f} Z" if pts else ""

    grid_lines = []
    for i in range(5):
        val = i * step_y
        y = pad_t + plot_h - (val / y_max) * plot_h
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#334155" stroke-dasharray="3 4" stroke-width="1"/>'
            f'<text x="{pad_l - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#94a3b8" font-size="11" font-family="ui-monospace, monospace">{val}</text>'
        )

    x_labels = []
    dots = []
    for idx, (label, val) in enumerate(days):
        x, y = pts[idx]
        if idx % 2 == 0 or idx == len(days) - 1:
            x_labels.append(
                f'<text x="{x:.1f}" y="{h - 20}" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="ui-monospace, monospace">{label}</text>'
            )
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#0d1117" stroke="#a78bfa" stroke-width="2">'
            f'<title>Day {label}: {val} contributions</title></circle>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Contribution Activity">
  <defs>
    <linearGradient id="actBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#131926"/>
    </linearGradient>
    <linearGradient id="lineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="50%" stop-color="#ec4899"/>
      <stop offset="100%" stop-color="#f59e0b"/>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#a78bfa" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#a78bfa" stop-opacity="0.0"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#actBg)" stroke="#30363d" stroke-width="1.5"/>
  <text x="{w/2}" y="30" text-anchor="middle" fill="#f8fafc" font-size="16" font-weight="700" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">Contribution Activity</text>
  <text x="{w/2}" y="50" text-anchor="middle" fill="#94a3b8" font-size="11" letter-spacing="1.2" font-family="ui-monospace, monospace">LAST 31 DAYS  •  {total} CONTRIBUTIONS  •  AUTO-UPDATED</text>
  {"".join(grid_lines)}
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="3" stroke-linecap="round"/>
  {"".join(dots)}
  {"".join(x_labels)}
</svg>'''
    with open(os.path.join(OUT_DIR, "activity-graph.svg"), "w", encoding="utf-8") as f:
        f.write(svg)


def render_donut_svg(title: str, subtitle: str, counts: dict, filename: str):
    w, h = 415, 220
    items = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:5]
    total = sum(v for _, v in items) or 1

    cx, cy, r = 325, 118, 50
    circumference = 2 * math.pi * r
    offset = 0.0
    arcs = []
    legend = []

    for idx, (lang, val) in enumerate(items):
        pct = (val / total) * 100
        seg = (val / total) * circumference
        color = LANG_COLORS.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])
        arcs.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="18" '
            f'stroke-dasharray="{seg:.2f} {circumference:.2f}" stroke-dashoffset="-{offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += seg
        ly = 74 + idx * 24
        legend.append(
            f'<rect x="24" y="{ly - 9}" width="10" height="10" rx="3" fill="{color}"/>'
            f'<text x="42" y="{ly}" fill="#e2e8f0" font-size="12.5" font-weight="600" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">{lang}</text>'
            f'<text x="195" y="{ly}" text-anchor="end" fill="#a78bfa" font-size="12" font-family="ui-monospace, monospace">{pct:.0f}%</text>'
        )

    top_label = f"{(items[0][1]/total)*100:.0f}% {items[0][0][:2].upper()}" if items else "N/A"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">
  <defs>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#131926"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#cardBg)" stroke="#30363d" stroke-width="1.5"/>
  <text x="24" y="36" fill="#f8fafc" font-size="16" font-weight="700" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">{title}</text>
  {"".join(legend)}
  {"".join(arcs)}
  <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#cbd5e1" font-size="11.5" font-weight="700" font-family="ui-monospace, monospace">{top_label}</text>
  <text x="24" y="{h - 16}" fill="#64748b" font-size="10" letter-spacing="1" font-family="ui-monospace, monospace">{subtitle}</text>
</svg>'''
    with open(os.path.join(OUT_DIR, filename), "w", encoding="utf-8") as f:
        f.write(svg)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    days = get_contributions_last_31_days(USERNAME)
    render_activity_svg(days)
    by_bytes, by_repo = get_languages(USERNAME)
    render_donut_svg("Top Languages by Code", "AUTO-UPDATED • PUBLIC REPOS", by_bytes, "top-langs-commit.svg")
    render_donut_svg("Top Languages by Repo", "PUBLIC REPOSITORIES", by_repo, "top-langs-repo.svg")
    print(f"Generated activity SVGs for {USERNAME} in {OUT_DIR}")


if __name__ == "__main__":
    main()
