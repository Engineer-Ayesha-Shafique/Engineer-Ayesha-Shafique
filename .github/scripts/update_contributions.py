"""Refresh the languages and star counts in the README's contribution table and fold long lists.

Rows between the two markers are sorted by stars. The first PAGE merged rows
stay visible, later ones go into "see more" sections of PAGE rows, and open
pull requests go into a section of their own.
"""

import json
import os
import re
import urllib.request
from functools import cache
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"
START, END = "<!-- contributions:start -->", "<!-- contributions:end -->"
HEADER = "| Project | Language | Stars | What went wrong | Status |\n|---|---|---|---|---|\n"
ROW = re.compile(r"(\| \[[^\]]+\]\(https://github\.com/([^/]+/[^/]+)/pull/\d+\) \| )[^|]+ \| [^|]+( \| .*)")
PAGE = 10


@cache
def details(repo):
    request = urllib.request.Request(f"https://api.github.com/repos/{repo}")
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    return data["language"] or "-", data["stargazers_count"]


def short(count):
    return str(count) if count < 1000 else f"{count / 1000:.1f}".removesuffix(".0") + "k"


def table(rows):
    lines = []
    for row in rows:
        language, stars = details(row[2])
        lines.append(f"{row[1]}{language} | {short(stars)}{row[3]}")
    return HEADER + "\n".join(lines)


def folded(title, rows):
    return f"<details>\n<summary>{title}</summary>\n\n{table(rows)}\n\n</details>"


def build(section):
    lines = [line for line in section.split("\n") if line.startswith("| [")]
    rows = [ROW.fullmatch(line) for line in lines]
    if not rows or None in rows:
        raise SystemExit("A row in the contribution table has an unexpected format")
    rows.sort(key=lambda row: -details(row[2])[1])
    merged = [row for row in rows if 'alt="merged"' in row[3]]
    waiting = [row for row in rows if 'alt="merged"' not in row[3]]

    blocks = [table(merged[:PAGE])]
    for first in range(PAGE, len(merged), PAGE):
        page = merged[first : first + PAGE]
        blocks.append(folded(f"see more: {first + 1} to {first + len(page)} of {len(merged)}", page))
    if waiting:
        blocks.append(folded(f"{len(waiting)} in review", waiting))
    return "\n\n".join(blocks)


def main():
    before, rest = README.read_text(encoding="utf-8").split(START)
    section, after = rest.split(END)
    README.write_text(f"{before}{START}\n\n{build(section)}\n\n{END}{after}", encoding="utf-8")


if __name__ == "__main__":
    main()
