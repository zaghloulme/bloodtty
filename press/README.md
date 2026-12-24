# Bloodtty 1.0 — Press Kit Index

Launch materials for **Bloodtty 1.0.0**, a fast, native, GPU-accelerated terminal
emulator for macOS and Linux, written in Blood. Everything here is
self-contained: press boilerplate, social copy, video storyboard, release notes,
FAQ, brand files, and screenshots.

**Quick links:** [Website](https://bloodtty.org) ·
[Download](https://bloodtty.org/download) · [Docs](https://bloodtty.org/docs) ·
[GitHub](https://github.com/zaghloulme/bloodtty) ·
[Releases](https://github.com/zaghloulme/bloodtty/releases) ·
[Sponsors](https://github.com/sponsors/zaghloulme)

![Bloodtty social card: red droplet prompt icon, wordmark, and tagline](brand/bloodtty-social.png)

---

## What's in this kit

| Path | What it is | Use it for |
| --- | --- | --- |
| [`press-kit.md`](press-kit.md) | Boilerplate (one-line, short, long), founder note placeholder, key facts, Ghostty-parity feature list, embedding core, measured-highlights disclaimer, brand notes, screenshot descriptions, contacts | Background for writers, reviewers, and interview prep |
| [`social-launch.md`](social-launch.md) | Ready-to-post copy for X, Bluesky, and Mastodon threads; Hacker News title and first comment; Reddit posts for r/terminal, r/programming, r/macapps, r/linux; Product Hunt listing and maker comment; alt text bank; posting checklist | Launch-day posting by the maintainer (nothing is posted automatically) |
| [`launch-storyboard.md`](launch-storyboard.md) | 72-second 1080p60 launch film script with timestamps, on-screen text, optional VO, captions/SRT, music cues, capture setup, 60-second cut, 9:16 vertical cut, and GIF plan | Video and GIF production |
| [`release-notes-v1.0.md`](release-notes-v1.0.md) | Polished 1.0.0 release notes: highlights, feature details, downloads, package availability, install commands for every channel, checksums, signing and update behavior, upgrade notes, known limitations, credits | GitHub Release body, website changelog, newsletter |
| [`faq.md`](faq.md) | Answers on Ghostty/iTerm2/Alacritty/Kitty/WezTerm comparisons, Windows, notarization/signing, telemetry and update checks, embedding, config, and support | Reviewer questions, community replies, website FAQ |
| [`screenshots/`](screenshots/) | Four 1720×1112 PNG screenshots | Articles, posts, galleries, Product Hunt |
| [`brand/`](brand/) | Icon, rounded icon, mark, wordmark, and social card in PNG and SVG, copied byte-for-byte from `assets/logo/` | Headers, thumbnails, avatars, link previews |
| [`media/`](media/) | Launch film, 1920×1080 poster, and GIFs produced alongside this kit (`bloodtty-launch.mp4`, `poster.png`, `tabs.gif`) | Social video, embeds, README demos |

---

## Screenshots

All screenshots are 2× PNG captures at 1720×1112 from Bloodtty's demo/headless
modes. They are byte-identical to the copies in `assets/screenshots/`
(`demo.png`, `splits.png`, `settings.png`, and `palette.png`, renamed here to
`command-palette.png`).

### Demo rendering — [`screenshots/demo.png`](screenshots/demo.png)

![Bloodtty terminal demo showing truecolor, styled underlines, Powerline, Unicode, links, and code](screenshots/demo.png)

Alt text: "Bloodtty terminal window showing colorful text styles, Unicode,
links, and code."

### Splits and tabs — [`screenshots/splits.png`](screenshots/splits.png)

![Bloodtty window split into three panes with two tabs and a focused-pane border](screenshots/splits.png)

Alt text: "Bloodtty terminal window with two tabs and a three-pane split; the
focused pane has a blue border."

### Settings and themes — [`screenshots/settings.png`](screenshots/settings.png)

![Bloodtty settings modal on the Appearance tab with theme cards and opacity controls](screenshots/settings.png)

Alt text: "Bloodtty Settings window on the Appearance tab with a theme grid and
controls for background opacity, glass blur, and inactive pane opacity."

### Command palette — [`screenshots/command-palette.png`](screenshots/command-palette.png)

![Bloodtty command palette with New Tab, Split Right, and Split Down results](screenshots/command-palette.png)

Alt text: "Bloodtty command palette listing tab and pane commands with keyboard
shortcut keycaps."

---

## Brand assets

| Asset | PNG | SVG | Dimensions |
| --- | --- | --- | --- |
| App icon (rounded dark tile) | [`brand/bloodtty-icon-rounded.png`](brand/bloodtty-icon-rounded.png) | [`brand/bloodtty-icon-rounded.svg`](brand/bloodtty-icon-rounded.svg) | 1024×1024 |
| App icon (full tile) | [`brand/bloodtty-icon.png`](brand/bloodtty-icon.png) | [`brand/bloodtty-icon.svg`](brand/bloodtty-icon.svg) | 1024×1024 |
| Mark (transparent) | [`brand/bloodtty-mark.png`](brand/bloodtty-mark.png) | [`brand/bloodtty-mark.svg`](brand/bloodtty-mark.svg) | 512×512 PNG |
| Wordmark | [`brand/bloodtty-wordmark.png`](brand/bloodtty-wordmark.png) | [`brand/bloodtty-wordmark.svg`](brand/bloodtty-wordmark.svg) | 1320×280 |
| Social card | [`brand/bloodtty-social.png`](brand/bloodtty-social.png) | [`brand/bloodtty-social.svg`](brand/bloodtty-social.svg) | 1280×640 |

Palette: Blood Red `#ff5666`, droplet gradient `#ff7d88 → #ff485b → #de2541 →
#9c0e28`, prompt cream `#fff6ee`, ink `#eef0f5`, secondary `#aab1c2`, background
`#1d2231 → #10121a → #07080d`. Site headline: "A terminal with a pulse." Usage
notes are in [`press-kit.md`](press-kit.md#brand-assets).

---

## Quick facts

| Item | Detail |
| --- | --- |
| Release | Bloodtty 1.0.0 (December 2026) |
| Platforms | macOS 15+ (universal), Linux x86_64 (Wayland/X11, Vulkan). **Windows is not supported in 1.0.0.** |
| Written in | Blood (toolchain 0.0.21) |
| License | MIT |
| Website / docs | <https://bloodtty.org> · <https://bloodtty.org/docs> |
| Source | <https://github.com/zaghloulme/bloodtty> |
| Maintainer | Zaghloul ([@zaghloulme](https://github.com/zaghloulme)) |
| Telemetry | No analytics, telemetry, or crash reporting. Update checks are on by default against official feeds and can be turned off in Settings. |
| macOS signing | Official release builds: Developer ID signed, hardened runtime, notarized, stapled. Dev/pre-notarization builds: ad-hoc signed and clearly marked. Homebrew casks only for notarized releases. Sparkle 2 EdDSA-signed appcast. |
| Linux signing | Packages signed with the Bloodtty archive GPG key (apt/RPM/Flatpak OSTree); AppImages carry checksums and AppImageUpdate metadata. |
| Packages in 1.0.0 | macOS DMG/ZIP, Homebrew cask, install script; Linux signed apt repo, AppImage, Flatpak (Flathub), RPM/COPR, AUR (`bloodtty`), install script |
| Embedding | `bloodtty.embed` in `embed/`: headless terminal engine with pure-Blood API, optional PTY session, and C ABI (static/shared library) |
| Sponsor goals | $99/year Apple Developer Program membership plus release infrastructure (signed repositories, Sparkle appcast, website) |

Full details and source citations: [`press-kit.md`](press-kit.md).

---

## Source notes and attribution

- Product facts, install commands, package names, feature counts, signing and
  update behavior, and limitations come from the current repository:
  `README.md`, `ROADMAP.md`, `PRIVACY.md`, `SECURITY.md`, `CODE_SIGNING.md`,
  `SPONSORS.md`, `THIRD_PARTY_NOTICES.md`, `EMBEDDING.md`, `embed/README.md`,
  `scripts/install.sh`, `scripts/uninstall.sh`, `scripts/package-linux.sh`,
  `scripts/package-mac-release.sh`, `.github/workflows/build.yml`, `core/`,
  `pkg/UPSTREAM.md`, `pkg/ui/terminal/README.md`, and the site data in
  `site/src/data/site.ts`.
- Measured highlights in [`press-kit.md`](press-kit.md#measured-highlights-internal-reference)
  come from `target/bench/latest.json` (run 2026-12-23, Apple M5, macOS 27.2.1,
  Bloodtty 0.1.0 dev build vs Ghostty 1.4.0). They are explicitly labeled
  internal and must be re-measured on 1.0.0 before public use.
- Screenshots are courtesy of Bloodtty; use them unaltered with attribution
  ("Screenshot courtesy of Bloodtty"). Brand assets are provided for editorial
  coverage of Bloodtty; the source code and repository assets remain under their
  stated licenses (MIT unless noted).
- `press/media/` assets were produced alongside this kit; see
  [`launch-storyboard.md`](launch-storyboard.md) for the full video and GIF spec.
- No test files are included in this kit.

---

## Before publishing — checklist

These repository items need a final check before launch copy goes live:

- [ ] **Version bump and tag.** `package.blood`, `core/package.blood`,
      `cli/package.blood`, `core/args.blood`, and `package.lock` still say
      `0.1.0` (`embed/package.blood` says `1.0.0`). Bump the root/CLI versions to
      `1.0.0`, update `site/src/data/site.ts` (`version` is `1.0.0`,
      `currentRelease` is still `0.1.0`, and the 1.0.0 release entry is marked
      `upcoming` with 0.1.0 marked `released`; flip those at launch), and cut
      `v1.0.0` so CI publishes `Bloodtty-1.0.0-*` assets and the
      `bloodtty_1.0.0_amd64.deb`.
- [ ] **Shipping channels match the copy.** `release-notes-v1.0.md` and
      `faq.md` describe notarized macOS releases, a Homebrew cask, Sparkle 2
      appcast, signed apt/RPM/Flatpak repos, AppImage, and AUR, following the
      current README/ROADMAP/CODE_SIGNING. At the time of writing,
      `.github/workflows/build.yml` and `scripts/` still build only the macOS
      zip/DMG and Linux tar.gz/.deb. Confirm every channel and signing step is
      actually published before launch, and remove or adjust any that are not.
- [ ] **Fill in channel identifiers.** The repo does not contain the Flathub app
      ID or the COPR/RPM repository URL; the release notes and FAQ point to
      `bloodtty.org/download` for those. Add the exact `flatpak install flathub
      <app-id>` and COPR/repo setup commands (see the HTML comment in
      `release-notes-v1.0.md`) once live. Confirm the AUR package `bloodtty`,
      Homebrew tap `zaghloulme/tap`, and the AppImage asset name.
- [ ] **Signing status.** Confirm the actual launch build matches the signing
      claims (Developer ID + hardened runtime + notarization + stapling for
      official releases; ad-hoc for pre-notarization/dev builds). If the Apple
      Developer Program membership is not active on launch day, switch the copy
      to the pre-notarization wording (Open Anyway, no Homebrew cask).
- [ ] **Retake screenshots.** `screenshots/settings.png` (and the other captures)
      show `0.1.0` in the Settings sidebar; recapture on 1.0.0 and refresh
      `assets/screenshots/` too.
- [ ] **Update checks copy.** Verify the Settings update-check toggle exists in
      the shipping build and that "on by default, off in Settings" is accurate.
- [ ] **Fill placeholders.** Founder note and quote approval (`press-kit.md`),
      press email, social handles, and the exact release date (set here as
      December 2026; site data says 2026-12-24).
- [ ] **Verify URLs and downloads.** `bloodtty.org`, `/download`, `/docs`,
      GitHub releases, `SHA256SUMS.txt`, Homebrew, apt, Flathub, COPR/AUR, and
      sponsor links all resolve.
- [ ] **Benchmarks.** Re-run the local bench on 1.0.0 if any performance numbers
      will be quoted publicly; otherwise keep them internal as labeled.
- [ ] **Founder note and handles.** Finalize the founder note in `press-kit.md`
      and confirm social handles before posting from
      [`social-launch.md`](social-launch.md).

---

## Folder tree

```text
press/
├── README.md                 # this index
├── press-kit.md              # boilerplate, facts, features, assets, contacts
├── social-launch.md          # X, Bluesky, Mastodon, HN, Reddit, Product Hunt
├── launch-storyboard.md      # 72s film, 60s cut, vertical cut, GIF plan
├── release-notes-v1.0.md     # release notes, install, checksums, limitations
├── faq.md                    # comparisons, platforms, signing, privacy, embedding
├── screenshots/
│   ├── demo.png
│   ├── splits.png
│   ├── settings.png
│   └── command-palette.png
├── brand/
│   ├── bloodtty-icon.png / .svg
│   ├── bloodtty-icon-rounded.png / .svg
│   ├── bloodtty-mark.png / .svg
│   ├── bloodtty-wordmark.png / .svg
│   └── bloodtty-social.png / .svg
└── media/
    ├── bloodtty-launch.mp4
    ├── poster.png
    └── tabs.gif
```
