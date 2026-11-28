import datetime
import json
import math
import os
import urllib.request

USERNAME = "komuishappy"
QUERY = """
query userContestRankingInfo($username: String!) {
  userContestRanking(username: $username) {
    rating
  }
  userContestRankingHistory(username: $username) {
    attended
    rating
    contest {
      startTime
    }
  }
}
"""


def fetch_history(username: str):
    payload = json.dumps({"query": QUERY, "variables": {"username": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://leetcode.com/graphql",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
            "Referer": f"https://leetcode.com/u/{username}/",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))["data"]

    history = [
        (int(item["contest"]["startTime"]), float(item["rating"]))
        for item in (data.get("userContestRankingHistory") or [])
        if item.get("attended")
    ]
    current = (data.get("userContestRanking") or {}).get("rating")
    return history, round(current) if current else (round(history[-1][1]) if history else 0)


def render_svg(history, current_rating: int, dark: bool) -> str:
    W, H = 500, 220
    pad_l, pad_r, pad_t, pad_b = 46, 22, 52, 34
    cw, ch = W - pad_l - pad_r, H - pad_t - pad_b

    if dark:
        bg, border, title_c, sub_c, grid_c, accent = "#1a1b27", "#292e42", "#c0caf5", "#7aa2f7", "#292e42", "#ffa116"
        dot_fill = "#1a1b27"
    else:
        bg, border, title_c, sub_c, grid_c, accent = "#ffffff", "#e5e7eb", "#111827", "#6b7280", "#f3f4f6", "#ffa116"
        dot_fill = "#ffffff"

    ratings = [r for _, r in history]
    times = [t for t, _ in history]
    max_r = max(ratings)
    min_r = min(ratings)
    y_min = math.floor((min_r - 80) / 100) * 100
    y_max = math.ceil((max_r + 80) / 100) * 100
    if y_max == y_min:
        y_max += 200

    t_min, t_max = times[0], times[-1]
    t_span = max(t_max - t_min, 1)

    def px(t):
        return pad_l + (t - t_min) / t_span * cw

    def py(r):
        return pad_t + ch - (r - y_min) / (y_max - y_min) * ch

    pts = [(px(t), py(r), t, r) for t, r in history]
    peak = max(pts, key=lambda p: p[3])

    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)
    area = f"{pts[0][0]:.1f},{pad_t + ch:.1f} " + poly + f" {pts[-1][0]:.1f},{pad_t + ch:.1f}"

    # Y ticks (4 evenly spaced)
    y_ticks_svg = []
    for i in range(4):
        val = y_min + (y_max - y_min) * i / 3
        y = py(val)
        y_ticks_svg.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W - pad_r}" y2="{y:.1f}" stroke="{grid_c}" stroke-width="1"/>'
            f'<text x="{pad_l - 8}" y="{y + 3.5:.1f}" text-anchor="end" font-size="10" fill="{sub_c}">{int(round(val))}</text>'
        )

    # X ticks (5 evenly spaced dates)
    x_ticks_svg = []
    for i in range(5):
        ts = t_min + t_span * i / 4
        x = px(ts)
        label = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%b %Y")
        x_ticks_svg.append(
            f'<text x="{x:.1f}" y="{H - 12}" text-anchor="middle" font-size="10" fill="{sub_c}">{label}</text>'
        )

    # Dots (keep clean if many contests)
    step = max(1, len(pts) // 35)
    dots_svg = [
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{dot_fill}" stroke="{accent}" stroke-width="1.5"/>'
        for x, y, _, _ in pts[::step]
    ]

    pill_x = max(pad_l + 24, min(W - pad_r - 24, peak[0]))
    pill_y = max(pad_t - 2, peak[1] - 18)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" fill="none">
  <defs>
    <linearGradient id="lcGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  </style>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{bg}" stroke="{border}"/>
  <text x="18" y="29" font-size="14" font-weight="700" fill="{title_c}">Rating History</text>
  <text x="122" y="29" font-size="14" font-weight="700" fill="{accent}">· {USERNAME}</text>
  <rect x="{W - 76}" y="13" width="56" height="22" rx="6" fill="{accent}"/>
  <text x="{W - 48}" y="28" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff">{current_rating}</text>
  {"".join(y_ticks_svg)}
  {"".join(x_ticks_svg)}
  <polygon points="{area}" fill="url(#lcGrad)"/>
  <polyline points="{poly}" fill="none" stroke="{accent}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>
  {"".join(dots_svg)}
  <circle cx="{peak[0]:.1f}" cy="{peak[1]:.1f}" r="5.5" fill="{accent}" fill-opacity="0.25"/>
  <circle cx="{peak[0]:.1f}" cy="{peak[1]:.1f}" r="3.2" fill="#ffffff" stroke="{accent}" stroke-width="2"/>
  <rect x="{pill_x - 20:.1f}" y="{pill_y - 12:.1f}" width="40" height="16" rx="4" fill="{accent}"/>
  <text x="{pill_x:.1f}" y="{pill_y - 0.5:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">{round(peak[3])}</text>
</svg>
'''


def main():
    os.makedirs("assets", exist_ok=True)
    history, current = fetch_history(USERNAME)
    if not history:
        raise RuntimeError(f"No attended contests found for {USERNAME}")
    with open("assets/leetcode-graph-light.svg", "w", encoding="utf-8") as f:
        f.write(render_svg(history, current, dark=False))
    with open("assets/leetcode-graph-dark.svg", "w", encoding="utf-8") as f:
        f.write(render_svg(history, current, dark=True))


if __name__ == "__main__":
    main()
