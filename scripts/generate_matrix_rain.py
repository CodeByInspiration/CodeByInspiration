import json
import os
import random
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "CodeByInspiration")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# GitHub Dark theme + Matrix neon palette
BG_COLOR = "#0d1117"
EMPTY_CELL = "#161b22"
LEVEL_COLORS = [
    "#161b22",  # 0 contributions
    "#0e4429",  # Level 1
    "#006d32",  # Level 2
    "#26a641",  # Level 3
    "#39d353",  # Level 4
]

MATRIX_CHARS = list("ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ01")

# Layout constants
COLS = 53
ROWS = 7
CELL_SIZE = 12
GAP = 3
STEP = CELL_SIZE + GAP
PADDING_X = 24
PADDING_TOP = 38
PADDING_BOTTOM = 22

WIDTH = PADDING_X * 2 + COLS * STEP - GAP
HEIGHT = PADDING_TOP + ROWS * STEP - GAP + PADDING_BOTTOM


def fetch_contributions(username: str, token: str) -> tuple[list[list[dict]], int]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "matrix-contribution-rain",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")

    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return calendar["weeks"], calendar["totalContributions"]


def level_to_index(level_str: str) -> int:
    mapping = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    return mapping.get(level_str, 0)


def build_svg(weeks: list[list[dict]], total_contributions: int) -> str:
    rng = random.Random(42)

    # Pad or trim to 53 weeks
    weeks = weeks[-COLS:]

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Matrix Code Rain GitHub Contributions for {USERNAME}">',
        "<defs>",
        '  <filter id="neon-glow" x="-40%" y="-40%" width="180%" height="180%">',
        '    <feGaussianBlur stdDeviation="2" result="blur"/>',
        '    <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "  </filter>",
        f'  <clipPath id="grid-clip"><rect x="{PADDING_X - 4}" y="{PADDING_TOP - 4}" width="{COLS * STEP + 4}" height="{ROWS * STEP + 4}" rx="6"/></clipPath>',
        "</defs>",
        "<style>",
        "  .title { font: 600 12px 'Courier New', Courier, monospace; fill: #39d353; letter-spacing: 0.8px; }",
        "  .meta { font: 400 11px 'Courier New', Courier, monospace; fill: #7ee787; opacity: 0.85; }",
        "  .rain-char { font: 700 10px 'Courier New', Courier, monospace; text-anchor: middle; }",
        "  @keyframes fall {",
        f"    0% {{ transform: translateY(-90px); opacity: 0; }}",
        "    10% { opacity: 0.95; }",
        "    85% { opacity: 0.85; }",
        f"    100% {{ transform: translateY({HEIGHT - PADDING_TOP + 50}px); opacity: 0; }}",
        "  }",
        "  @keyframes pulse {",
        "    0%, 100% { opacity: 0.85; }",
        "    50% { opacity: 1; }",
        "  }",
        "  .stream { animation-name: fall; animation-timing-function: linear; animation-iteration-count: infinite; }",
        "  .active-cell { animation: pulse 3.2s ease-in-out infinite; }",
        "</style>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="10" fill="{BG_COLOR}" stroke="#1f2937" stroke-width="1"/>',
        f'<text x="{PADDING_X}" y="23" class="title">{USERNAME} // MATRIX_CONTRIBUTION_RAIN</text>',
        f'<text x="{WIDTH - PADDING_X}" y="23" text-anchor="end" class="meta">{total_contributions:,} contributions (last year)</text>',
        '<g id="contribution-grid">',
    ]

    # Render 53x7 contribution cells
    for col_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        x = PADDING_X + col_idx * STEP
        for row_idx, day in enumerate(days):
            y = PADDING_TOP + row_idx * STEP
            lvl = level_to_index(day.get("contributionLevel", "NONE"))
            fill = LEVEL_COLORS[lvl]
            count = day.get("contributionCount", 0)
            date = day.get("date", "")

            extra_attrs = ""
            if lvl >= 3:
                delay = round(rng.uniform(0, 3), 2)
                extra_attrs = f' class="active-cell" filter="url(#neon-glow)" style="animation-delay:{delay}s"'
            elif lvl > 0:
                extra_attrs = ' opacity="0.9"'

            svg_parts.append(
                f'  <rect x="{x}" y="{y}" width="{CELL_SIZE}" height="{CELL_SIZE}" rx="2" fill="{fill}"{extra_attrs}>'
                f"<title>{date}: {count} contributions</title></rect>"
            )

    svg_parts.append("</g>")
    svg_parts.append('<g id="matrix-rain" clip-path="url(#grid-clip)">')

    # Render falling Matrix character streams aligned to the columns
    for col_idx in range(COLS):
        if rng.random() < 0.25:
            continue  # Leave occasional gaps for natural rain density

        cx = PADDING_X + col_idx * STEP + CELL_SIZE / 2
        duration = round(rng.uniform(2.6, 5.8), 2)
        delay = round(rng.uniform(-5.5, 0), 2)
        stream_len = rng.randint(4, 7)

        svg_parts.append(
            f'  <g class="stream" style="animation-duration:{duration}s; animation-delay:{delay}s;">'
        )
        for i in range(stream_len):
            ch = rng.choice(MATRIX_CHARS)
            cy = PADDING_TOP + i * 11
            if i == stream_len - 1:
                color = "#d2ffd2"  # Bright leading character
                opacity = "0.95"
            elif i == stream_len - 2:
                color = "#39d353"
                opacity = "0.85"
            else:
                color = "#26a641"
                opacity = str(round(0.25 + (i / stream_len) * 0.45, 2))

            svg_parts.append(
                f'    <text x="{cx}" y="{cy}" class="rain-char" fill="{color}" opacity="{opacity}">{ch}</text>'
            )
        svg_parts.append("  </g>")

    svg_parts.append("</g>")
    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def main() -> None:
    weeks, total = fetch_contributions(USERNAME, TOKEN)
    svg = build_svg(weeks, total)
    os.makedirs("/tmp", exist_ok=True)
    out_path = os.environ.get("OUTPUT_PATH", "/tmp/matrix-rain.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {out_path} for {USERNAME} ({total} contributions)")


if __name__ == "__main__":
    main()
