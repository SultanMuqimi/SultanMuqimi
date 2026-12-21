"""Refresh the profile statistics and weekly activity chart."""
import json
import subprocess
from datetime import date
from pathlib import Path

query = """
query {
  user(login: "SultanMuqimi") {
    followers { totalCount }
    repositories(first: 1, privacy: PUBLIC, ownerAffiliations: [OWNER]) { totalCount }
    contributionsCollection {
      startedAt endedAt
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      contributionCalendar {
        weeks { contributionDays { contributionCount } }
      }
    }
  }
}"""
result = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + query])
user = json.loads(result)["data"]["user"]
activity = user["contributionsCollection"]
weeks = activity["contributionCalendar"]["weeks"]
counts = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
peak = max(1, max(counts))
width = 18 * len(counts)
chart = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 88">',
    '  <defs><linearGradient id="bars" x2="0" y2="1">',
    '    <stop stop-color="#edb777"/><stop offset="1" stop-color="#b46841"/>',
    '  </linearGradient></defs>',
]
for i, count in enumerate(counts):
    height = max(4, round(80 * count / peak)) if count else 2
    fill = "url(#bars)" if count else "#80919e"
    chart.append(f'  <rect x="{18*i+2}" y="{84-height}" width="14" height="{height}" rx="2" fill="{fill}"/>')
chart.append("</svg>")
Path("assets/activity.svg").write_text("\n".join(chart) + "\n", encoding="utf-8")

start, end = [date.fromisoformat(activity[key][:10]) for key in ("startedAt", "endedAt")]
readme = Path("README.md")
doc = readme.read_text(encoding="utf-8")
before, rest = doc.split("<!-- stats:start -->")
_, after = rest.split("<!-- stats:end -->")
stats = f"""<!-- stats:start -->
| Public repos | Followers | Commits | Pull requests | Issues opened |
| :---: | :---: | :---: | :---: | :---: |
| **{user['repositories']['totalCount']}** | **{user['followers']['totalCount']}** | **{activity['totalCommitContributions']}** | **{activity['totalPullRequestContributions']}** | **{activity['totalIssueContributions']}** |

<sub>Weekly contributions · {start:%d %b %Y} – {end:%d %b %Y}</sub>

<img src="./assets/activity.svg" width="100%" alt="Weekly GitHub contributions over the past year">
<!-- stats:end -->"""
readme.write_text(before + stats + after, encoding="utf-8")
