# Madhav <sub>· @hakarrr</sub>

**Open-source security engineering · Go, Python, C**

I work on scanners, crawlers, and binary analysis tools. I’m especially interested in failures that look like success: a scanner that misses a result, an updater that overwrites a local file, or a parser that returns the wrong value without an error.

[**Selected work**](#selected-work) · [All merged PRs](https://github.com/search?q=is%3Apr+is%3Amerged+author%3Ahakarrr+is%3Apublic&type=pullrequests) · [Open PRs](https://github.com/search?q=is%3Apr+is%3Aopen+author%3Ahakarrr+is%3Apublic&type=pullrequests)

## Selected work

**Nuclei · Put limits on what the scanner reads**  
Added a shared bounded reader and tests for oversized inputs, so certificate, key, and OpenAPI files aren’t read into memory without a limit. I also worked on making template verification independent of cached trust decisions.  
[Bound file and stream reads #8370](https://github.com/projectdiscovery/nuclei/pull/8370) · [Template verification #8093](https://github.com/projectdiscovery/nuclei/pull/8093)

**Maigret · Protect changes made through the web UI**  
Moved CSRF enforcement into a shared request hook and added a regression test that checks that a rejected request leaves proxy settings unchanged.  
[Web UI CSRF protection #3556](https://github.com/soxoj/maigret/pull/3556)

**radare2 · Make binary plist parsing more reliable**  
Fixed memory cleanup on parser error paths and corrected how the parser reads `false` and 64-bit integers.  
[Binary plist fixes #27679](https://github.com/radareorg/radare2/pull/27679)

**career-ops · Keep local files out of updater writes**  
Validated an incoming release’s file list before applying updates, kept protected user files out of the write set, and added regression coverage for failed updates.  
[Updater path validation and recovery #7250](https://github.com/career-ops-hq/career-ops/pull/7250)

## Contribution log

<!-- live:summary -->
<p>
  <strong>1.1k+</strong> merged PRs&nbsp;&nbsp;·&nbsp;&nbsp;<strong>93</strong> upstream repositories&nbsp;&nbsp;·&nbsp;&nbsp;<sub>as of December 25, 2026</sub>
</p>
<!-- /live:summary -->

<details>
<summary>Project breakdown and counting method</summary>

<a href="https://github.com/projectdiscovery"><strong>ProjectDiscovery</strong></a> · 537 merged PRs · <img src="https://img.shields.io/badge/stars%20across%20contributed%20repos-117.4k-ffb700?style=flat" alt="Combined stars of the ProjectDiscovery repositories I contributed to"><br>
<a href="https://github.com/projectdiscovery/nuclei"><strong>Nuclei</strong></a> · 233 · &#11088; 34.0k<br>
<a href="https://github.com/projectdiscovery/katana"><strong>Katana</strong></a> · 83 · &#11088; 18.0k<br>
<a href="https://github.com/projectdiscovery/httpx"><strong>httpx</strong></a> · 27 · &#11088; 10.8k<br>
<a href="https://github.com/projectdiscovery/cloudlist"><strong>Cloudlist</strong></a> · 16 · &#11088; 1.1k<br>
<a href="https://github.com/projectdiscovery/uncover"><strong>Uncover</strong></a> · 15 · &#11088; 3.1k<br>
<sub>+ 163 more across 31 repos</sub>

<a href="https://github.com/career-ops-hq/career-ops"><strong>career-ops</strong></a> · 184 merged PRs<br>
<a href="https://github.com/radareorg/radare2"><strong>radare2</strong></a> · 96 merged PRs<br>
<a href="https://github.com/soxoj/maigret"><strong>Maigret</strong></a> · 106 merged PRs

<!-- live:speedrun -->
<p>
  <strong>1.1k+</strong> merged PRs<br>
  <sub>October 25 to December 25, 2026, from the first merge to today. Merged PRs only, from GitHub search <code>is:pr is:merged author:hakarrr is:public</code> (1.1k+ logged out). Outside this account's own repositories: 1.1k+, across 93 repositories (<code>-user:hakarrr</code>).</sub>
</p>
<!-- /live:speedrun -->

</details>

<details>
<summary>After hours</summary>

<a href="https://music.apple.com/gb/album/forever-young/65122585?i=65122547"><img src="https://raw.githubusercontent.com/hakarrr/hakarrr/main/assets/music-card.svg" height="120" alt="Last played: Forever Young by Alphaville"></a><br>
<img src="https://raw.githubusercontent.com/hakarrr/hakarrr/main/assets/posters-strip.png" width="420" alt="A strip of four personal posters">

</details>
