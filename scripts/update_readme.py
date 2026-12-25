import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

USER = "hakarrr"
README = "README.md"
IST = timezone(timedelta(hours=5, minutes=30))



def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-tracker"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and attempt < 3:
                time.sleep(15)
                continue
            raise


def merged_prs():
    """Return public merged-PR rows and an exact total_count-derived total.

    Search is capped at 1,000 results per query. Use total_count directly when
    the public total is below the cap. Above it, partition by creation year
    (then recursively split any still-capped range) and sum those exact counts.
    Pages are used only for the per-repository breakdown, and are validated
    against each total_count so an incomplete fetch fails closed.
    """
    from datetime import date, timedelta

    out = []
    seen = set()
    total = 0
    this_year = datetime.now(IST).year

    def fetch(start=None, end=None, page=1):
        q = "author:%s+is:pr+is:merged+is:public" % USER
        if start is not None:
            q += "+created:%s..%s" % (start.isoformat(), end.isoformat())
        return api("https://api.github.com/search/issues?q=%s&per_page=100&page=%d" % (q, page))

    def collect(start, end, first):
        nonlocal total
        count = first["total_count"]
        if first.get("incomplete_results"):
            raise RuntimeError("GitHub returned incomplete results for %s..%s" % (start, end))
        if count >= 1000:
            if start >= end:
                raise RuntimeError("Single-day search reached GitHub's 1,000-result cap: %s" % start)
            midpoint = start + (end - start) // 2
            left_end = midpoint
            right_start = midpoint + timedelta(days=1)
            collect(start, left_end, fetch(start, left_end, 1))
            collect(right_start, end, fetch(right_start, end, 1))
            return

        total += count
        pages = (count + 99) // 100
        range_ids = set()
        for page in range(1, pages + 1):
            data = first if page == 1 else fetch(start, end, page)
            if data.get("incomplete_results"):
                raise RuntimeError("GitHub returned incomplete page %d for %s..%s" % (page, start, end))
            for it in data["items"]:
                repo = it["repository_url"].split("/repos/")[1]
                key = (repo.lower(), it["number"])
                if key in range_ids:
                    continue
                range_ids.add(key)
                if key in seen:
                    continue
                seen.add(key)
                merged_at = (it.get("pull_request") or {}).get("merged_at")
                if merged_at:
                    out.append((repo, datetime.fromisoformat(merged_at.replace("Z", "+00:00"))))
        if len(range_ids) != count:
            raise RuntimeError("GitHub count/page mismatch for %s..%s: %d != %d" % (start, end, len(range_ids), count))

    all_public = fetch()
    if all_public.get("incomplete_results"):
        raise RuntimeError("GitHub returned incomplete public merged-PR count")
    if all_public["total_count"] < 1000:
        collect(None, None, all_public)
    else:
        for year in range(2008, this_year + 1):
            start, end = date(year, 1, 1), date(year, 12, 31)
            collect(start, end, fetch(start, end, 1))
    if len(out) != total:
        raise RuntimeError("Public merged PR total mismatch: total_count=%d, rows=%d" % (total, len(out)))
    return out, total


_stars = {}


def stars(repo):
    if repo not in _stars:
        _stars[repo] = api("https://api.github.com/repos/" + repo)["stargazers_count"]
    return _stars[repo]


def k(n):
    return "%.1fk" % (n / 1000.0)


def headline(n):
    """Headline merged-PR count as a bucket rather than an exact number.

    Floor to the nearest hundred, express in thousands with one decimal, drop
    a trailing .0 and append a plus: 1035 -> "1k+", 1100 -> "1.1k+",
    1264 -> "1.2k+". Below a thousand the bucket is the floored hundreds
    ("950+"), since "0.9k+" reads wrong.
    """
    if n < 1000:
        return "%d+" % (n // 100 * 100)
    text = "%.1f" % ((n // 100) / 10.0)
    if text.endswith(".0"):
        text = text[:-2]
    return text + "k+"


def day(d):
    return "%s %d" % (d.strftime("%B"), d.day)


FEATURED = [
    {"name": "Maigret", "target": "soxoj/maigret", "scope": "repo"},
    {"name": "ProjectDiscovery", "target": "projectdiscovery", "scope": "org"},
    {"name": "career-ops", "target": "career-ops-hq/career-ops", "scope": "repo"},
    {"name": "radare2", "target": "radareorg/radare2", "scope": "repo"},
    {"name": "ARTeX", "target": "BaaRai/ARTeX", "scope": "repo",
        "logo": "https://raw.githubusercontent.com/BaaRai/ARTeX/main/web/src/app/icon.png"},
]     


def project_count(project, counts):
    target = project["target"].lower()
    if project["scope"] == "org":
        return sum(n for repo, n in counts.items() if repo.startswith(target + "/"))
    return counts[target]


def render_project(project, count):
    name = project["name"]
    target = project["target"]
    owner = target.split("/")[0]
    logo = project.get("logo", f"https://github.com/{owner}.png?size=96")
    return (
        f'<td align="center" width="20%"><a href="https://github.com/{target}">'
        f'<img src="{logo}" width="48" alt="{name}"/><br/>'
        f'<strong>{name}</strong></a><br/>{count} merged PRs</td>'
    )


def main():
    from collections import Counter
    all_prs, total = merged_prs()
    prs = [(r, t) for r, t in all_prs if r.split("/")[0].lower() != USER]
    counts = Counter(repo.lower() for repo, _ in prs)
    cells = "".join(render_project(p, project_count(p, counts)) for p in FEATURED)

    bodies = {"orgs": "<table><tr>" + cells + "</tr></table>", "summary": f'<p><strong>{headline(total)}</strong> merged PRs · <strong>{len(set(r.lower() for r, _ in prs))}</strong> upstream repositories</p>'}
    text = open(README, encoding="utf-8").read()
    for key, body in bodies.items():
        pattern = r"(<!-- live:%s -->).*?(<!-- /live:%s -->)" % (key, key)
        text, n = re.subn(pattern, lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
        if n != 1: raise SystemExit("Marker missing: " + key)
    open(README, "w", encoding="utf-8").write(text)

if __name__ == "__main__":
    main()
