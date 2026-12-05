#!/usr/bin/env python3
"""Refresh the "Latest releases" strip on development.html from the GitHub API.

Takes every Lombo-Forge repo with a card on the page, reads its latest release, and
rewrites the list between the releases:start / releases:end markers with the newest five.
Uses GITHUB_TOKEN if set (higher rate limit), otherwise anonymous.
"""
import datetime, html, json, os, re, sys, urllib.error, urllib.request

PAGE = os.path.join(os.path.dirname(__file__), "..", "development.html")
START, END = "<!-- releases:start -->", "<!-- releases:end -->"
SHOW = 5


def latest(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio-release-refresh"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:  # repo has no release yet
            return None
        raise


def render(releases):
    items = []
    for repo, rel in releases:
        day = datetime.date.fromisoformat(rel["published_at"][:10])
        items.append(f'<li><a href="{html.escape(rel["html_url"])}" target="_blank" rel="noopener noreferrer">'
                     f'<b>{html.escape(repo.split("/")[1])}</b> {html.escape(rel["tag_name"])}</a>'
                     f'<time datetime="{day}">{day.strftime("%b")} {day.day}, {day.year}</time></li>')
    return START + '\n    <ul class="release-strip">' + "".join(items) + "</ul>\n    " + END


def main():
    page = open(PAGE, encoding="utf-8").read()
    if page.count(START) != 1 or page.count(END) != 1:
        sys.exit("release markers missing or repeated in development.html")
    repos = sorted(set(re.findall(r'<h3><a href="https://github\.com/(Lombo-Forge/[^"/]+)"', page)))
    found = []
    for repo in repos:
        try:
            rel = latest(repo)
        except Exception as e:  # one bad repo must not wipe the strip
            print(f"skip {repo}: {e}", file=sys.stderr)
            continue
        if rel and rel.get("published_at"):
            found.append((repo, rel))
    if not found:
        print("no releases found, strip left as is")
        return
    found.sort(key=lambda x: x[1]["published_at"], reverse=True)
    new = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: render(found[:SHOW]), page, flags=re.S)
    if new != page:
        open(PAGE, "w", encoding="utf-8").write(new)
        print("updated")
    else:
        print("no changes")


if __name__ == "__main__":
    main()
