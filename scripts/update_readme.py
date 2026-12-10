import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

USER = "hakarrr"
README = "README.md"
EXCLUDE = {"radareorg/radare2-testbins"}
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
    items = []
    for page in range(1, 16):
        q = "author:%s+is:pr+is:merged" % USER
        data = api("https://api.github.com/search/issues?q=%s&per_page=100&page=%d" % (q, page))
        items += data["items"]
        if len(data["items"]) < 100:
            break
        time.sleep(2)
    out = []
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        if repo.split("/")[0].lower() == USER:
            continue
        if repo.lower() in EXCLUDE:
            continue
        merged_at = (it.get("pull_request") or {}).get("merged_at")
        if merged_at:
            out.append((repo, datetime.fromisoformat(merged_at.replace("Z", "+00:00"))))
    return out


_stars = {}


def stars(repo):
    if repo not in _stars:
        _stars[repo] = api("https://api.github.com/repos/" + repo)["stargazers_count"]
    return _stars[repo]


def k(n):
    return "%.1fk" % (n / 1000.0)


def day(d):
    return "%s %d" % (d.strftime("%B"), d.day)


def main():
    prs = merged_prs()
    now = datetime.now(IST)
    # radare2: trufae squash-merges by hand and closes the PR without a GitHub
    # merged_at, so is:merged misses them. Master-verified hakarrr commits from
    # closed-unmerged PRs (tiers A and B only), counted 2026-12-09.
    RADARE2_LANDED_NOT_MARKED_MERGED = 33
    total = len(prs) + RADARE2_LANDED_NOT_MARKED_MERGED
    first = min(t for _, t in prs).astimezone(IST)
    days = (now.date() - first.date()).days + 1
    counts = {}
    for repo, _ in prs:
        counts[repo.lower()] = counts.get(repo.lower(), 0) + 1
    counts["radareorg/radare2"] = counts.get("radareorg/radare2", 0) + RADARE2_LANDED_NOT_MARKED_MERGED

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

    speed = (
        "<p>\n  <strong>%d</strong> merged PRs<br>\n"
        "  <sub>%s to %s, from the first merge to today. Merged PRs only, counted from GitHub.</sub>\n</p>"
        % (total, day(first), date_to))
    summary = (
        "<p>\n  <strong>%d</strong> merged PRs&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%d</strong> upstream repositories%s"
        "&nbsp;&nbsp;·&nbsp;&nbsp;<sub>as of %s</sub>\n</p>" % (total, len(counts), top_txt, date_to))

    for key, body in (("speedrun", speed), ("summary", summary)):
        pat = r"(<!-- live:%s -->\n).*?(\n<!-- /live:%s -->)" % (key, key)
        text, n = re.subn(pat, lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
        if n != 1:
            raise SystemExit("marker missing: " + key)

    open(README, "w", encoding="utf-8").write(text)
    print(total, days, len(counts), top, pd_stars)


main()
