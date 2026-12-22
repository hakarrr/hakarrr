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

# Repos listed as rows in the ProjectDiscovery cell; the "+ N more across M repos"
# line covers every other ProjectDiscovery repo contributed to.
PD_SHOWN = [
    "projectdiscovery/nuclei",
    "projectdiscovery/katana",
    "projectdiscovery/httpx",
    "projectdiscovery/cloudlist",
    "projectdiscovery/uncover",
]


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


def main():
    all_prs, total = merged_prs()
    # Headline is the exact public merged-PR total, matching the logged-out profile link.
    # Rows, repo count and the org headers stay external-only: repositories
    # this account does not own.
    prs = [(r, t) for r, t in all_prs if r.split("/")[0].lower() != USER]
    now = datetime.now(IST)
    # The profile counts GitHub merges only (is:merged), by his decision on
    # 11 December 2026: nothing inferred, nothing landed by hand. Hand-applied
    # landings that closed without a GitHub merge are deliberately out, and the
    # radare2 commits that never had a PR are not PRs at all. Do not add a
    # hand-landed constant back here. Rows aggregate by exact repo, so radare2
    # never picks up radareorg/radare2-testbins, which stays in the total.
    first = min(t for _, t in all_prs).astimezone(IST)
    days = (now.date() - first.date()).days + 1
    counts = {}
    for repo, _ in prs:
        counts[repo.lower()] = counts.get(repo.lower(), 0) + 1

    text = open(README, encoding="utf-8").read()
    names = {}
    for repo in counts:
        names[repo] = repo.split("/")[1]
    names["projectdiscovery"] = "ProjectDiscovery"

    # per-repo rows: <a href=".../ORG/REPO"><strong>NAME</strong></a> · N · ⭐ 12.3k
    def repo_row(m):
        key = m.group(2).lower()
        return "%s%d%s%s" % (m.group(1), counts.get(key, 0), m.group(3), k(stars(key)))
    text = re.sub(r'(<a href="https://github\.com/([^/"]+/[^/"]+)"><strong>[^<]*</strong></a> · )\d+( · &#11088; )[\d.]+k',
                  repo_row, text)

    # headers: repo header = that repo; org header = real total across every repo in that org
    def header(m):
        key = m.group(2).lower()
        if "/" in key:
            n = counts.get(key, 0)
        else:
            n = sum(c for r, c in counts.items() if r.startswith(key + "/"))
        return "%s%d%s" % (m.group(1), n, m.group(3))
    text = re.sub(r'(<a href="https://github\.com/([^"]+)"><strong>[^<]*</strong></a> · )\d+( merged PRs)', header, text)

    # "+ N more" = repo count minus the PR links shown for it
    def more(m):
        before = text_so_far[:m.start()]
        last = list(re.finditer(r'· (\d+)(?: merged PRs)? ·', before))[-1]
        shown = len(re.findall(r'<code>#', before[last.end():]))
        return "<sub>+ %d more</sub>" % (int(last.group(1)) - shown)
    text_so_far = text
    text = re.sub(r'<sub>\+ \d+ more</sub>', more, text)

    # ProjectDiscovery: combined stars across every PD repo contributed to,
    # and the merged/repo remainder below the rows shown.
    pd = [r for r in counts if r.startswith("projectdiscovery/")]
    pd_stars = sum(stars(r) for r in pd)

    def badge(m):
        return m.group(1) + k(pd_stars) + m.group(2)
    text, n = re.subn(r'(stars%20across%20contributed%20repos-)[\d.]+k(-ffb700)', badge, text)
    if n != 1:
        raise SystemExit("PD stars badge missing")

    rest_merged = sum(counts[r] for r in pd) - sum(counts.get(r, 0) for r in PD_SHOWN)
    rest_repos = len(pd) - len(PD_SHOWN)

    def across(m):
        return "<sub>+ %d more across %d repos</sub>" % (rest_merged, rest_repos)
    text, n = re.subn(r'<sub>\+ \d+ more across \d+ repos</sub>', across, text)
    if n != 1:
        raise SystemExit("PD remainder line missing")

    top = []
    top_txt = "".join("&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%d</strong> in %s" % (counts[r], names[r]) for r in top)
    date_to = "%s, %d" % (day(now), now.year)

    # Every statement of the overall merged total is the same bucket: the
    # headline, the speedrun line and the logged-out figure in the method
    # sentence. Per-repo values stay exact, and the search link lets anyone
    # read the real number for themselves.
    speed = (
        "<p>\n  <strong>%s</strong> merged PRs<br>\n"
        "  <sub>%s to %s, from the first merge to today. Merged PRs only, from GitHub search "
        "<code>is:pr is:merged author:hakarrr is:public</code> (%s logged out). Outside this account's own "
        "repositories: %s, across %d repositories (<code>-user:hakarrr</code>).</sub>\n</p>"
        % (headline(total), day(first), date_to, headline(total), headline(len(prs)), len(counts)))
    summary = (
        "<p>\n  <strong>%s</strong> merged PRs&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%d</strong> upstream repositories%s"
        "&nbsp;&nbsp;·&nbsp;&nbsp;<sub>as of %s</sub>\n</p>" % (headline(total), len(counts), top_txt, date_to))

    for key, body in (("speedrun", speed), ("summary", summary)):
        pat = r"(<!-- live:%s -->\n).*?(\n<!-- /live:%s -->)" % (key, key)
        text, n = re.subn(pat, lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
        if n != 1:
            raise SystemExit("marker missing: " + key)

    open(README, "w", encoding="utf-8").write(text)
    print(total, days, len(counts), top, pd_stars)


if __name__ == "__main__":
    main()
