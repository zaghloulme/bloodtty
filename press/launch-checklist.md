# Bloodtty launch checklist

## Before posting

- [ ] `v1.0.4` release is published with signed/notarized DMG, ZIP, `appcast.xml`, `appcast-metadata.json`, `SHA256SUMS.txt`.
- [ ] Homebrew tap points to `v1.0.4` and is pushed.
- [ ] `https://bloodtty.org` is deployed and shows the new hero, screenshots/video and install command.
- [ ] GitHub description/topics are updated.
- [ ] README renders screenshots, install command and automation/embedding examples.
- [ ] AppleScript example runs against the installed release.
- [ ] `embed/examples/minimal.c` builds and runs.
- [ ] Launch video is uploaded and linked in `press/launch-post.md` and on the homepage.
- [ ] All links in the post resolve: site, GitHub, releases, press kit, discussions.
- [ ] Verify clean install with the one-line script and Homebrew cask.

## Posting order

1. **Website + GitHub release:** publish the release notes and launch post on `bloodtty.org`; pin a GitHub Discussion or link to the release.
2. **Hacker News:** use the Show HN format for the engineering story (“I built a native macOS terminal in Blood — and it passes 614 xterm conformance checks”). Include the website link, demo video, honest limitations and install command.
3. **Blood community:** share the language/build story and invite contributors.
4. **macOS/developer communities:** share the scriptable/embeddable angle with screenshots and a short demo.
5. **Product Hunt / directories:** post after the first feedback round and any urgent bug fixes.

## Response rules

- Reply to every technical question with facts or a reproducible command.
- Do not claim Bloodtty is better than Ghostty or any other terminal without identical-host evidence; link benchmark scripts instead.
- Do not overstate early-stage support or production readiness.
- Log every reported bug in the issue tracker and ship a quick follow-up release if needed.

## After launch

- Track release downloads, website referrers, stars, issues and discussions daily for the first week.
- Publish follow-up posts from `press/launch-post.md` topics: VT conformance, C embedding, AppleScript automation.
- Keep small releases frequent and include screenshots/changelog.
