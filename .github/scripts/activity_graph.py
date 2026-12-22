#!/usr/bin/env python3
"""Render a GitHub-style contribution graph SVG for a user.

Usage: GITHUB_TOKEN=<token> python3 activity_graph.py <username> <output.svg>

Fetches the public contribution calendar via the GitHub GraphQL API and
writes a self-contained dark-themed SVG (works on GitHub light and dark
profile backgrounds). Stdlib only.
"""

import json
import os
import sys
import urllib.request
from datetime import date

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
TEXT = "#c9d1d9"
CARD = "#0d1117"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

CELL = 10
STEP = 13
MARGIN = 15
TOP = 42


def level(count):
    if count <= 0:
        return 0
    if count <= 3:
        return 1
    if count <= 6:
        return 2
    if count <= 9:
        return 3
    return 4


def fetch_calendar(username, token):
    body = json.dumps({"query": QUERY, "variables": {"login": username}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "activity-graph-script",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(calendar):
    weeks = calendar["weeks"]
    total = calendar["totalContributions"]
    today = date.today()

    grid_w = len(weeks) * STEP
    width = grid_w + 2 * MARGIN
    height = TOP + 7 * STEP + 42

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" rx="6" fill="{CARD}"/>',
        f'<text x="{MARGIN}" y="24" fill="{TEXT}" font-size="14">'
        f"{total} contributions in the last year</text>",
    ]

    last_month = None
    for w, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        first = date.fromisoformat(days[0]["date"])
        if first.month != last_month:
            parts.append(
                f'<text x="{MARGIN + w * STEP}" y="{TOP - 8}" fill="{TEXT}" '
                f'font-size="10">{MONTHS[first.month - 1]}</text>'
            )
            last_month = first.month
        for d, day in enumerate(days):
            day_date = date.fromisoformat(day["date"])
            if day_date > today:
                continue
            x = MARGIN + w * STEP
            y = TOP + d * STEP
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{COLORS[level(day["contributionCount"])]}">'
                f"<title>{day['contributionCount']} contributions on {day['date']}</title>"
                f"</rect>"
            )

    legend_y = TOP + 7 * STEP + 18
    parts.append(f'<text x="{MARGIN}" y="{legend_y + 8}" fill="{TEXT}" font-size="10">Less</text>')
    lx = MARGIN + 32
    for color in COLORS:
        parts.append(
            f'<rect x="{lx}" y="{legend_y}" width="{CELL}" height="{CELL}" rx="2" fill="{color}"/>'
        )
        lx += STEP
    parts.append(f'<text x="{lx + 4}" y="{legend_y + 8}" fill="{TEXT}" font-size="10">More</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: activity_graph.py <username> <output.svg>")
    username, output = sys.argv[1], sys.argv[2]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN env var is required")
    calendar = fetch_calendar(username, token)
    svg = render(calendar)
    with open(output, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {output} ({calendar['totalContributions']} contributions)")


if __name__ == "__main__":
    main()
