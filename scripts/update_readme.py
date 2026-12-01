import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

USER = "hakarrr"
README = "README.md"
EXTRA = {"radareorg/radare2": ["radareorg/radare2-testbins"]}
IST = timezone(timedelta(hours=5, minutes=30))


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-tracker"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def merged_prs():
    items = []
    for page in range(1, 11):
        q = "author:%s+is:pr+is:merged" % USER
        data = api("https://api.github.com/search/issues?q=%s&per_page=100&page=%d" % (q, page))
        items += data["items"]
        if len(data["items"]) < 100:
            break
    out = []
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        if repo.split("/")[0].lower() == USER:
            continue
        merged_at = (it.get("pull_request") or {}).get("merged_at")
        if merged_at:
            out.append((repo, datetime.fromisoformat(merged_at.replace("Z", "+00:00"))))
    return out


def day(d):
    return "%s %d" % (d.strftime("%B"), d.day)


def main():
    prs = merged_prs()
    now = datetime.now(IST)
    total = len(prs)
    first = min(t for _, t in prs).astimezone(IST)
    days = (now.date() - first.date()).days + 1
    per_day = total / days
    counts = {}
    for repo, _ in prs:
        counts[repo.lower()] = counts.get(repo.lower(), 0) + 1

    text = open(README, encoding="utf-8").read()
    names = {}

    def row(m):
        repo = m.group(2).lower()
        names[repo] = re.sub(r"^ProjectDiscovery · ", "", m.group(3))
        n = counts.get(repo, 0) + sum(counts.get(x, 0) for x in EXTRA.get(repo, []))
        return "%s%d%s" % (m.group(1), n, m.group(4))

    text = re.sub(
        r'(<a href="https://github\.com/([^/"]+/[^/"]+)">.*?</a></td>\s*<td><strong>([^<]*)</strong> · )\d+( merged PRs)',
        row, text, flags=re.S)

    top = [r for r in sorted(counts, key=lambda r: -counts[r]) if r in names][:2]
    top_txt = "".join("&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%d</strong> in %s" % (counts[r], names[r]) for r in top)
    date_to = "%s, %d" % (day(now), now.year)

    speed = (
        "<p>\n  <strong>%d</strong> merged PRs in <strong>%d days</strong>&nbsp;&nbsp;·&nbsp;&nbsp;"
        "<strong>%.1f</strong> per day&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%.1f</strong> per week<br>\n"
        "  <sub>%s to %s, from the first merge to today. Merged PRs only, counted from GitHub.</sub>\n</p>"
        % (total, days, per_day, per_day * 7, day(first), date_to))
    summary = (
        "<p>\n  <strong>%d</strong> merged PRs&nbsp;&nbsp;·&nbsp;&nbsp;<strong>%d</strong> upstream repositories%s"
        "&nbsp;&nbsp;·&nbsp;&nbsp;<sub>as of %s</sub>\n</p>" % (total, len(counts), top_txt, date_to))

    for key, body in (("speedrun", speed), ("summary", summary)):
        pat = r"(<!-- live:%s -->\n).*?(\n<!-- /live:%s -->)" % (key, key)
        text, n = re.subn(pat, lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
        if n != 1:
            raise SystemExit("marker missing: " + key)

    open(README, "w", encoding="utf-8").write(text)
    print(total, days, len(counts), top)


main()
