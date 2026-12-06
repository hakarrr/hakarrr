import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

USER = "hakarrr"
README = "README.md"
EXTRA = {}
EXCLUDE = {"radareorg/radare2-testbins"}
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
        if repo.lower() in EXCLUDE:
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
    counts = {}
    for repo, _ in prs:
        counts[repo.lower()] = counts.get(repo.lower(), 0) + 1

    text = open(README, encoding="utf-8").read()
    names = {}
    for repo in counts:
        names[repo] = repo.split("/")[1]
    names["projectdiscovery"] = "ProjectDiscovery"

    # per-repo rows: <a href=".../ORG/REPO"><strong>NAME</strong></a> · N ·
    def repo_row(m):
        n = counts.get(m.group(2).lower(), 0)
        return "%s%d%s" % (m.group(1), n, m.group(3))
    text = re.sub(r'(<a href="https://github\.com/([^/"]+/[^/"]+)"><strong>[^<]*</strong></a> · )\d+( · &#11088;)',
                  repo_row, text)

    # headers: org (no slash) = sum of every repo under it; repo = that repo
    def header(m):
        key = m.group(2).lower()
        if "/" in key:
            n = counts.get(key, 0)
        else:
            n = sum(v for r, v in counts.items() if r.startswith(key + "/"))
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

    # other ProjectDiscovery repos, so the header total is the sum of what is listed
    listed = set(re.findall(r'<a href="https://github\.com/(projectdiscovery/[^"/]+)"><strong>', text.split("<!-- live:pd-others -->")[0]))
    others = sorted([r for r in counts if r.startswith("projectdiscovery/") and r not in listed],
                    key=lambda r: (-counts[r], r))
    line = " · ".join('<a href="https://github.com/%s"><strong>%s</strong></a> %d' % (r, r.split("/")[1], counts[r]) for r in others)
    body = "<sub>Also merged in %d more repos: </sub>%s<br>" % (len(others), line)
    text, k = re.subn(r"(<!-- live:pd-others -->\n).*?(\n<!-- /live:pd-others -->)",
                      lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
    if k != 1:
        raise SystemExit("marker missing: pd-others")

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
    print(total, days, len(counts), top)


main()
