# Bloodtty 1.0 — Launch Video Storyboard

**Master deliverable:** 72-second launch film, 1920×1080, 60 fps, stereo, optional
voiceover, burned-in captions plus `.srt`. Plus a 60-second cut, a 45-second
9:16 vertical cut, and a GIF set.

**Rules for the edit**

- Use real screen capture from Bloodtty 1.0.0 running on macOS and on Linux
  (Wayland and X11). Do not mock up UI, invent terminal output, or animate fake
  benchmarks.
- If a shot cannot be captured cleanly (for example Kitty graphics on the Linux
  test machine), cut it or replace it with another real feature. Do not simulate
  it.
- Keep the tone plain: dark UI, real cursor movement, restrained labels. No
  spinning logos, no meme edits, no "blazing fast" claims.
- Every claim on screen must match [`press-kit.md`](press-kit.md) and the
  repository README.

---

## 1. Capture and prep

| Item | Setting |
| --- | --- |
| Master | 1920×1080, 60 fps, 16:9. Capture at 4K (3840×2160) when available so the vertical cut can crop cleanly. |
| Theme and font | Blood Dark; SF Mono or JetBrains Mono, 15–16 pt; cursor block, steady or standard blink; background opacity 100% for Linux, glass/vibrancy on for the macOS hero shot. |
| Desktop | Clean dark wallpaper, auto-hidden dock/panel, Do Not Disturb on, no notifications, no personal files, no tokens in history. Use neutral hostnames such as `bloodtty-demo` and `demo-host`. |
| macOS capture | OBS Studio with ScreenCaptureKit or equivalent 60 fps recorder; hardware encoder; record app + system audio separately if needed. |
| Linux capture (Wayland) | OBS Studio with PipeWire screen capture on GNOME/KDE Wayland, or `wf-recorder -f wayland.mp4 -r 60` on wlroots compositors. Verify 60 fps with `ffprobe`. |
| Linux capture (X11) | OBS Studio X11 capture or `ffmpeg -f x11grab -framerate 60 -video_size 1920x1080 -i :0.0 -c:v libx264 -preset fast -crf 16 x11.mp4`. Verify 60 fps. |
| Linux hardware | Real GPU with a working Vulkan driver, or a GPU-accelerated VM. Software Vulkan is acceptable only if motion stays smooth at 60 fps. |
| Linux Quick Terminal shot | Only if the Wayland session supports layer-shell and global shortcuts (for example KDE Plasma Wayland). Label it `supported Wayland compositors`; do not imply Quick Terminal works on X11 or every Wayland desktop. |
| Audio | 48 kHz stereo, master at −14 LUFS integrated, true peak −1 dB. Music must be original, commissioned, or CC0; no recognizable commercial tracks. |
| Captions | Burned-in open captions (bottom center, max two lines) plus a matching `.srt`. Use the VO lines verbatim. |
| Graphics | Brand gradient backgrounds (`#1d2231 → #10121a → #07080d`, optional warm `#741b29` glow), accent `#ff5666`, cream `#fff6ee`, text `#eef0f5`, secondary `#aab1c2`. Lower-thirds max one at a time, 28–34 px medium sans. |

**Real commands used in the film** (rehearse these; output must be real):

```sh
bloodtty +version
bloodtty +validate-config
bloodtty +list-themes --color=dark | head -5
bloodtty +ssh -- demo-host          # then on the remote: echo $TERM  ->  xterm-bloodtty
bloodtty --demo --headless-mode settings --screenshot /tmp/b.png
echo "$XDG_SESSION_TYPE / $WAYLAND_DISPLAY"   # Wayland shot
echo "$XDG_SESSION_TYPE / $DISPLAY"           # X11 shot
```

macOS shortcuts used: Cmd+T (new tab), Cmd+D (split right), Cmd+Shift+D (split
down), Cmd+F (find), Cmd+Shift+P (command palette). Quick terminal is shown with
a user-configured hotkey and labeled as such. Open Settings from the gear icon in
the tab bar or the command palette entry "Open Settings."

Linux shortcuts used: Ctrl+Shift+T (new tab), Ctrl+Shift+O (split right),
Ctrl+Shift+E (split down), Ctrl+Shift+P (command palette), Ctrl+, (settings).

---

## 2. Master timeline (72 seconds / 1:12)

| Time | Scene | Format | Music / sound |
| --- | --- | --- | --- |
| 0:00–0:04 | 1. Cold open | Motion graphic | Low pulse starts; cursor blinks and key ticks |
| 0:04–0:10 | 2. Title card | Motion graphic | First beat and logo hit |
| 0:10–0:20 | 3. macOS: tabs, splits, quick terminal | Screen capture + labels | Steady beat; split whooshes; drop thump on quick terminal |
| 0:20–0:32 | 4. Linux: Wayland and X11 | Screen capture + labels | Beat continues; filter sweep on Wayland → X11 cut |
| 0:32–0:40 | 5. Terminal core demo | Screen capture close-ups | Brighter arpeggio enters; soft ticks |
| 0:40–0:48 | 6. Themes, config, live reload | Screen capture + split-screen | Arpeggio continues; subtle shimmer on theme change |
| 0:48–0:56 | 7. CLI, SSH, headless screenshots | Screen capture close-ups | Sparse beat; soft riser at 0:54–0:56 |
| 0:56–1:02 | 8. Privacy and trust card | Typographic card | Music drops to warm pad; soft pulse per line |
| 1:02–1:12 | 9. End card | Motion graphic | Resolved final chord at 1:02; fade 1:10–1:12 |

**Music brief:** minimal warm electronic pulse, about 100 BPM, no vocals, no
big drops, nothing that sounds like an ad for a crypto app. A single low pulse
opens the film, drums enter at 0:04, a light arpeggio lifts the feature section
at 0:32, the track drops to a pad for the trust card, and resolves on the end
card. Every on-screen action gets at most a soft UI tick or a short whoosh.

---

## 3. Scene-by-scene

### Scene 1 — Cold open (0:00–0:04)

- **Picture:** Near-black frame. At 0:00.3 a cream prompt cursor blinks once. At
  0:01.0, `bloodtty` types out in mono type, one character per 0.12 s. At 0:02.8
  the red droplet mark fades/settles in behind the prompt as a subtle logo
  reveal. At 0:03.8 hard cut on the beat.
- **On-screen text:** `$ bloodtty` (typing); no other copy.
- **Optional VO:** "This is Bloodtty." (0:01.0–0:03.0, low and dry)
- **Captions:** `[soft cursor blink]` + `[typing]` (sound captions only if no VO).
- **Music/SFX:** Low sub pulse fades in at 0:00.5; five soft key ticks; a light
  whoosh into 0:04. No melody yet.
- **Vertical:** Same, centered; type at 96 px mono, crop tight.

### Scene 2 — Title card (0:04–0:10)

- **Picture:** Brand gradient background with warm glow. At 0:04 the rounded app
  icon lands left of the wordmark "bloodtty" (use `brand/bloodtty-wordmark.svg`
  or rebuild from the icon + type). At 0:05 the tagline fades in. At 0:06.5 three
  small pills appear beneath: `1.0`, `macOS 15+`, `Linux x86_64`, and `MIT`.
  Slow 2% push-in for life. Hold still from 0:08.5 to 0:10.
- **On-screen text:** `bloodtty` · "A fast, native terminal emulator written in
  Blood." · `1.0` `macOS 15+` `Linux x86_64` `MIT`
- **Optional VO:** "A fast, native terminal emulator for macOS and Linux, written
  in Blood." (0:04.8–0:09.2)
- **Captions:** "A fast, native terminal emulator for macOS and Linux, written in
  Blood."
- **Music/SFX:** First beat lands at 0:04.0; a soft logo hit with short tail; no
  extra SFX during the hold.
- **Vertical:** Icon above wordmark, tagline wrapped to two lines, pills in one
  row if legible or stacked two per row; hold to 0:03 of the vertical cut.

### Scene 3 — macOS: tabs, splits, quick terminal (0:10–0:20)

- **Picture (0:10–0:16):** Real macOS desktop, dark wallpaper with a visible color
  area behind the window. Bloodtty is open with glass/vibrancy enabled. Slowly
  push in from the full window to the tab bar.
  - 0:10.5 Cmd+T opens a second tab in the home directory.
  - 0:11.5 Cmd+D splits right; 0:12.3 Cmd+Shift+D splits down. Type
    `bloodtty +version` in the new split. Type `git status -sb` in another pane.
  - 0:13.8 Drag a tab to reorder it; highlight the active-pane blue border as
    focus moves.
  - 0:14.8 Grab the divider and resize a split slightly, then type one more
    command.
- **Picture (0:16–0:20):** Press the configured quick-terminal hotkey. The
  drop-down terminal slides from the top edge over the current window. Run
  `bloodtty +version` and `date`; press the hotkey again and it slides away. Add
  a small lower-left note: "Quick terminal shown with a user-configured hotkey."
- **On-screen text (lower third, one at a time):**
  - 0:10.3–0:12.6: `macOS · AppKit + Metal`
  - 0:12.8–0:15.6: `Tabs, splits, drag to reorder`
  - 0:15.8–0:20.0: `Quick terminal · global hotkey`
  - Persistent tiny footnote during 0:16–0:20: `Shown with a configured hotkey`
- **Optional VO:** "On macOS, it's AppKit and Metal: native tabs, splits,
  vibrancy, and a quick terminal on a global hotkey." (0:10.4–0:16.2)
- **Captions:** "On macOS: AppKit and Metal, tabs and splits, and a quick terminal
  on a global hotkey." plus `[window slides in]` only if useful.
- **Optional added beats (only if clean):** a one-second Quick Look preview over
  a file path, or a Shortcuts action triggering a new Bloodtty window. Do not
  force either into the 10-second slot; they are covered in press copy.
- **Music/SFX:** Beat continues; soft whoosh on each split (max two, keep quiet);
  short low thump when the quick terminal drops in; key clicks low in the mix.
- **Vertical:** Crop to the tab bar + two panes for splits; for quick terminal,
  crop the top 60% of the screen where the drop-down lands. Use 96 px headline
  "macOS · native" if cropping hides the tab bar.

### Scene 4 — Linux: Wayland and X11 (0:20–0:32)

- **Picture (0:20–0:26), Wayland:** Linux desktop in a Wayland session (GNOME or
  KDE Plasma; pick one and keep the shell consistent). Launch Bloodtty from the
  app grid or run `bloodtty`. In the terminal type
  `echo "$XDG_SESSION_TYPE / $WAYLAND_DISPLAY"` and let the real output sit on
  screen for a beat (`wayland / wayland-0` or equivalent). Open a split with
  Ctrl+Shift+O and run `uname -sr`; switch theme once via the command palette
  (Ctrl+Shift+P, type "theme" or use the settings modal). Show the window moving
  smoothly on the desktop. If the compositor supports layer-shell and global
  shortcuts (for example KDE Plasma Wayland), optionally trigger Quick Terminal
  at 0:24.5 and label it `Quick Terminal · supported Wayland compositors`. Skip
  that beat on GNOME or if the compositor does not support it.
- **Picture (0:26–0:32), X11:** Cut (match frame, same window position) to an X11
  session on the same wallpaper. Run `echo "$XDG_SESSION_TYPE / $DISPLAY"` and
  leave the real output visible (`x11 / :0`). Open a new tab (Ctrl+Shift+T), split
  with Ctrl+Shift+O, run `bloodtty +list-themes --color=dark | head -5`. Resize
  the window once.
- **On-screen text:**
  - 0:20.3–0:25.8: `Linux · Wayland · wgpu / Vulkan`
  - 0:26.2–0:32.0: `Linux · X11 · wgpu / Vulkan`
  - 0:29.0–0:32.0 (small, top right): `Same app, same config`
- **Optional VO:** "On Linux, a native Wayland and X11 client on Vulkan."
  (0:20.5–0:24.5)
- **Captions:** "On Linux, Bloodtty runs as a native Wayland and X11 client on
  Vulkan."
- **Music/SFX:** Beat continues; one short filter sweep across the 0:26 cut; soft
  tick on tab/split creation; no extra whooshes.
- **Vertical:** Best shot for the vertical cut: show the session command output
  in a tight crop (top half), then the split layout (bottom half) with the label
  "Wayland" then "X11". Do not show both sessions side by side at this size; cut
  between them.

### Scene 5 — Terminal core demo (0:32–0:40)

- **Picture:** Full-window `bloodtty --demo` close-up on Blood Dark. Slow vertical
  pan and push-in across the real demo content, timed to labels:
  - 0:32.0–0:34.3: truecolor gradient, ANSI 16 swatches, bold/italic/dim/strike/
    reverse styles.
  - 0:34.3–0:36.3: single, double, curly, dotted, and dashed underlines;
    sparkline and Powerline blocks.
  - 0:36.3–0:37.8: CJK text, emoji, flags, and links; then open the find bar
    (Cmd+F / Ctrl+Shift+F), search `greet`, and show the match highlight.
  - 0:37.8–0:40.0: real Kitty graphics image displayed inside the terminal (for
    example via `kitty +kitten icat` if available on the capture machine). If
    that capture is not clean, replace this beat with scrolling the Blood code
    sample and selecting text instead.
- **On-screen text (one chip at a time):**
  - 0:32.2: `Truecolor · styled underlines · Kitty keyboard`
  - 0:34.5: `Sparkline · Powerline · Unicode`
  - 0:36.5: `Find · reflow · OSC 8 links`
  - 0:38.0: `Kitty graphics`
- **Optional VO:** "Truecolor, styled underlines, Unicode, search, Kitty
  graphics. The terminal features you expect." (0:32.4–0:37.6)
- **Captions:** "Truecolor, styled underlines, Unicode, search, and Kitty
  graphics."
- **Music/SFX:** Arpeggio enters at 0:32.0; quiet UI ticks on find open and match
  jump; no music stings per label.
- **Vertical:** Use the underline/sparkline section as a tall crop with a large
  headline "Truecolor. Styled underlines. Unicode." Then cut to the find bar
  highlight. Skip Kitty graphics in the vertical cut if the crop is unclear.

### Scene 6 — Themes, config, live reload (0:40–0:48)

- **Picture (0:40–0:44):** Open Settings (gear icon in the tab bar, or command
  palette → "Open Settings") over the demo. On Appearance, click through themes:
  Blood Dark → Catppuccin Mocha → Gruvbox Light → Blood Dark. Show the live theme
  change behind/in the settings preview. Adjust Background opacity one notch and
  back; on macOS toggle Glass blur on and off once. Keep the pointer slow and
  deliberate.
- **Picture (0:44–0:48):** Split-screen: a plain text editor on the left with
  `~/.config/bloodtty/config.toml` open; terminal on the right. Change
  `theme = "Blood Dark"` to `theme = "Tokyo Night"` and save; the terminal
  updates live. Then change `font_size = 14` to `font_size = 16`, save, and show
  the text resize. Cut to the command palette (Cmd+Shift+P / Ctrl+Shift+P),
  type `split`, and run `Split Right` for a quick final beat.
- **On-screen text:**
  - 0:40.2–0:43.8: `42 built-in themes + Ghostty theme files`
  - 0:44.2–0:47.8: `TOML config · live reload · 211 Ghostty keys`
  - 0:46.8–0:48.0 (small): `Command palette`
- **Optional VO:** "Already use Ghostty? Two hundred and eleven config keys,
  themes, and actions carry over." (0:40.4–0:45.2) — read "211" as "two hundred
  and eleven."
- **Captions:** "42 built-in themes plus Ghostty theme files. 211 Ghostty config
  keys carry over, with live reload."
- **Music/SFX:** Arpeggio continues; soft shimmer on each theme change (very low);
  keyboard ticks while editing config.
- **Vertical:** Theme grid close-up for 3 s ("Ghostty-compatible themes"), then
  config edit close-up for 4 s ("Live reload"). The command palette appears in
  the `palette-splits.gif` and can be one quick shot if time allows.

### Scene 7 — CLI, SSH, headless screenshots (0:48–0:56)

- **Picture (0:48–0:51):** Clean terminal, large type (increase font size for
  legibility). Type `bloodtty +validate-config`, then
  `bloodtty +list-themes --color=dark | head -5`. Let the output land.
- **Picture (0:51–0:54):** Type `bloodtty +ssh -- demo-host`. On the remote prompt
  type `echo $TERM` so `xterm-bloodtty` appears. Add a small corner label
  "demo host" so viewers know it is a test machine.
- **Picture (0:54–0:56):** Back on the local prompt, run
  `bloodtty --demo --headless-mode settings --screenshot /tmp/b.png && file /tmp/b.png`.
  Cut for the last 0.6 s to the generated PNG popped over the terminal (real
  output file) with a small label `1720×1112 PNG`.
- **On-screen text:**
  - 0:48.2–0:51.0: `+ commands for config and themes`
  - 0:51.2–0:54.0: `+ssh · xterm-bloodtty terminfo`
  - 0:54.2–0:56.0: `Headless PNG screenshots`
- **Optional VO:** "Plus a CLI built for scripts and SSH, with headless
  screenshots." (0:48.4–0:53.2)
- **Captions:** "A CLI for config checks, SSH terminfo, and headless PNG
  screenshots."
- **Music/SFX:** Beat thins out; fast soft typing; a soft riser from 0:54.5 into
  the cut at 0:56.0.
- **Vertical:** Keep only the `+ssh` `echo $TERM` beat (2.5 s) and the headless
  PNG pop (1.5 s) in the vertical cut; crop tight to the output text and repeat
  the key term in the headline.

### Scene 8 — Privacy and trust card (0:56–1:02)

- **Picture:** Full-frame brand gradient. Centered, left-aligned stack of short
  lines in large cream sans, each appearing on a soft pulse:
  - 0:56.0: "No analytics."
  - 0:57.0: "No telemetry."
  - 0:58.0: "No crash reporting."
  - 0:59.2 (smaller): "Update checks are opt-out in Settings."
  - 1:00.2 (smaller): "MIT licensed · Public CI builds · SHA-256 checksums."
  - 1:00.8 (footnote, secondary text): "Official macOS builds: Developer ID
    signed, notarized, stapled."
- **Optional VO:** "No analytics. No telemetry. No crash reporting." (0:56.2–0:59.2)
- **Captions:** Same as VO, then "Update checks can be turned off in Settings.
  MIT licensed. Public CI builds. SHA-256 checksums." (on screen 0:59–1:02; keep
  the full line in the `.srt` for accessibility).
- **Music/SFX:** Drums drop out at 0:56.0; warm pad holds; three soft low pulses
  under the three lines; no whooshes.
- **Vertical:** "No analytics. No telemetry. No crash reporting." stacked at
  72 px, then "Update checks are opt-out." and "MIT · Public CI · SHA-256" below;
  hold 3 s. This card doubles as an X/Bluesky image post.

### Scene 9 — End card (1:02–1:12)

- **Picture:** Brand gradient with glow. At 1:02 the rounded icon + wordmark are
  centered, with "Bloodtty 1.0" beneath. At 1:03 the primary URL
  `bloodtty.org` appears in cream semibold. At 1:04 a secondary line appears:
  `github.com/zaghloulme/bloodtty`. At 1:05 the footer line:
  `Free and open source (MIT) · Sponsor: github.com/sponsors/zaghloulme`. Hold
  completely still from 1:06 to 1:12 so viewers can read or screenshot; only the
  small cream cursor in the icon/prompt blinks subtly if desired.
- **On-screen text:**
  - `Bloodtty 1.0`
  - `A fast, native terminal for macOS and Linux`
  - `bloodtty.org`
  - `github.com/zaghloulme/bloodtty`
  - `MIT · macOS + Linux · No analytics or telemetry`
- **Optional VO:** "Bloodtty 1.0. Free and open source. Download at bloodtty dot
  org." (1:03.0–1:07.5)
- **Captions:** Same as VO; add "Not affiliated with Ghostty or Anomaly." as a
  small legal line in the description or end card (optional on screen).
- **Music/SFX:** Final chord lands at 1:02.0; fade to silence by 1:12.0. No
  whooshes on text lines.
- **Vertical:** Icon, wordmark, "1.0", URL, GitHub line; hold 6–8 s; caption
  "Free & open source (MIT)" above the URL.

---

## 4. Optional voiceover script (full read)

Read at a calm, conversational pace. Total spoken time is about 35 seconds, with
gaps between scenes. Read "211" as "two hundred and eleven."

| Time | Line |
| --- | --- |
| 0:01.0–0:03.0 | This is Bloodtty. |
| 0:04.8–0:09.2 | A fast, native terminal emulator for macOS and Linux, written in Blood. |
| 0:10.4–0:16.2 | On macOS, it's AppKit and Metal: native tabs, splits, vibrancy, and a quick terminal on a global hotkey. |
| 0:20.5–0:24.5 | On Linux, a native Wayland and X11 client on Vulkan. |
| 0:32.4–0:37.6 | Truecolor, styled underlines, Unicode, search, Kitty graphics. The terminal features you expect. |
| 0:40.4–0:45.2 | Already use Ghostty? Two hundred and eleven config keys, themes, and actions carry over. |
| 0:48.4–0:53.2 | Plus a CLI built for scripts and SSH, with headless screenshots. |
| 0:56.2–0:59.2 | No analytics. No telemetry. No crash reporting. |
| 1:03.0–1:07.5 | Bloodtty 1.0. Free and open source. Download at bloodtty dot org. |

**No-VO version:** keep the same `.srt` captions at the same timings and rely on
the on-screen labels plus music/SFX. The film must make sense muted.

---

## 5. Caption file (`.srt`)

```srt
1
00:00:01,000 --> 00:00:03,000
This is Bloodtty.

2
00:00:04,500 --> 00:00:09,200
A fast, native terminal emulator for macOS and Linux, written in Blood.

3
00:00:10,300 --> 00:00:16,400
On macOS: AppKit and Metal, native tabs and splits, vibrancy, and a quick terminal on a global hotkey.

4
00:00:20,300 --> 00:00:25,500
On Linux: a native Wayland and X11 client on Vulkan.

5
00:00:32,200 --> 00:00:37,800
Truecolor, styled underlines, Unicode, search, and Kitty graphics.

6
00:00:40,300 --> 00:00:45,400
42 built-in themes plus Ghostty theme files. 211 Ghostty config keys, with live reload.

7
00:00:48,200 --> 00:00:53,500
A CLI for config checks, SSH terminfo, and headless PNG screenshots.

8
00:00:56,000 --> 00:01:01,800
No analytics. No telemetry. No crash reporting. Update checks can be turned off in Settings. MIT licensed, public CI builds, SHA-256 checksums.

9
00:01:03,000 --> 00:01:08,000
Bloodtty 1.0. Free and open source. Download at bloodtty dot org.
```

For the vertical cut, split long captions (3, 6, 8) into shorter 2-line cards at
42–48 px with a 65% dark backing plate.

---

## 6. 60-second cut

Trim to 60.0 s total; same 1080p60 spec, same music (re-timed or looped cleanly),
and the same VO lines trimmed where noted.

| Time | Content |
| --- | --- |
| 0:00–0:03 | Cold open: cursor types `bloodtty`; cut before logo settle. |
| 0:03–0:08 | Title card: wordmark, tagline, `1.0 · macOS + Linux · MIT`. |
| 0:08–0:17 | macOS: start on glass window, Cmd+T, Cmd+D split, type, quick terminal in/out (2 s). Drop the tab drag. |
| 0:17–0:27 | Linux: 5 s Wayland (`echo $XDG_SESSION_TYPE / $WAYLAND_DISPLAY`, split), 5 s X11 (`echo $XDG_SESSION_TYPE / $DISPLAY`, split). |
| 0:27–0:37 | Core + themes: pan across underline/Unicode demo (4 s), Settings theme switch (3 s), config live-reload edit (3 s). Drop Kitty graphics and palette beat. |
| 0:37–0:44 | CLI/SSH: `+ssh` → `echo $TERM` (3.5 s), headless PNG pop (1.5 s), `+validate-config` flash (2 s). |
| 0:44–0:49 | Privacy card: "No analytics", "No telemetry", "No crash reporting", update-check opt-out, MIT/CI/checksum line; hold long enough to read. |
| 0:49–1:00 | End card: same elements, hold 8 s after the last line lands. |

VO for the 60-second cut: drop "This is Bloodtty" if the 3 s open feels rushed;
keep lines 2–9 at their new scene positions. Update the `.srt` timings to match.

---

## 7. Vertical cut (9:16, 1080×1920, 45 seconds)

**Approach:** capture the source at 4K so 9:16 crops stay sharp (a 1215×2160 crop
scaled to 1080×1920). When a shot cannot crop cleanly, place the 16:9 clip in the
upper 55% on a dark brand-gradient card with a 2-line caption block in the lower
45%. Never stretch or letterbox with black bars.

**Safe areas:** keep text and key UI between 200 px from the top and 320 px from
the bottom (platform UI zones); 72 px side margins. Headlines 72–96 px bold;
captions 42–48 px; minimum 60% contrast; one idea per screen.

| Time | Picture | On-screen text |
| --- | --- | --- |
| 0:00–0:03 | Black; large cream cursor types `bloodtty`; red droplet snaps in | `Native terminal.` then `macOS + Linux` |
| 0:03–0:11 | macOS crops: split opening (Cmd+D, Cmd+Shift+D), quick terminal dropping from the top | `macOS · AppKit + Metal` / `Tabs, splits, quick terminal` |
| 0:11–0:19 | Linux crops: real `wayland / wayland-0` output and split; then real `x11 / :0` output and split | `Linux · Wayland + X11` / `wgpu / Vulkan` |
| 0:19–0:27 | Core close-up: underlines/sparkline scroll, then Settings theme grid + live theme switch | `Truecolor · Unicode · Kitty graphics` / `42 themes + Ghostty config` |
| 0:27–0:35 | `+ssh` close-up showing `xterm-bloodtty`; then headless PNG pop; then quick typographic card | `+ssh · xterm-bloodtty` / `Headless PNG screenshots` / `No analytics. No telemetry. No crash reporting.` |
| 0:35–0:45 | End card: icon + wordmark, "Bloodtty 1.0", URL, GitHub line; tiny cursor blink; hold last 6 s | `Bloodtty 1.0` / `bloodtty.org` / `Free & open source (MIT)` |

**Vertical audio:** same master music, trimmed from 0:00 with the end chord
landing at 0:35 and fading by 0:45; either carry the VO lines or run text-only.
Always burn in captions. Export H.264 MP4 (1080×1920, 60 fps, 10–14 Mbps) and a
cover frame PNG at 0:36.

---

## 8. GIF plan

**Specs:** 720–800 px wide, 24–30 fps, 4–7 s, ≤ 8 MB each (GitHub and social
limits), no audio, seamless loop (match first and last frame; 0.6 s hold at the
end), 2–4 word burned-in label, brand-dark background, cursor highlighted. Export
with `gifski` or ffmpeg (`palettegen` + `paletteuse`, 128 colors, bayer dithering).
Keep MP4/WebM versions for sites that prefer video.

| File | Length | What happens | Size target | Where to use |
| --- | --- | --- | --- | --- |
| `gif/splits.gif` | 6 s | New tab (Cmd+T), split right (Cmd+D), split down (Cmd+Shift+D), one command typed, drag-reorder the tab. Label: `Tabs & splits`. | ≤ 6 MB | README hero, GitHub release, social replies |
| `gif/quick-terminal.gif` | 5 s | macOS: hotkey drops quick terminal from top, runs `bloodtty +version`, hotkey hides it. Label: `Quick terminal (macOS)` + small `configured hotkey`. | ≤ 4 MB | README features, X/Bluesky/Mastodon follow-up, r/macapps |
| `gif/themes.gif` | 6 s | Settings Appearance grid: Blood Dark → Catppuccin Mocha → Gruvbox Light → Blood Dark with live preview. Label: `42 themes + Ghostty themes`. | ≤ 6 MB | README, site, Product Hunt comment |
| `gif/palette-splits.gif` | 5 s | Command palette (Cmd+Shift+P), type `split`, run Split Right, pane opens. Label: `Command palette`. | ≤ 4 MB | Site features, r/terminal, Mastodon |
| `gif/linux-wayland.gif` | 6 s | Wayland session: `echo $WAYLAND_DISPLAY`, open tab/split with Ctrl+Shift shortcuts, switch theme once. Label: `Linux · Wayland`. | ≤ 6 MB | r/linux, Linux section of site, release notes |
| `gif/cli-ssh.gif` | 6 s | `+validate-config`, then `+ssh -- demo-host`, then `echo $TERM` → `xterm-bloodtty`. Label: `+ssh · xterm-bloodtty`. | ≤ 4 MB | r/terminal, r/programming, README CLI section |

**Minimum set if time is short:** `splits.gif`, `quick-terminal.gif`,
`themes.gif`. Keep a poster PNG for each GIF (frame 0) for platforms that show a
still until play. Supply alt text: describe the action and the visible text, not
the file.

**GIF capture notes**

- Lock the window size (for example 1280×800 at 1× or 2×) before recording; crop
  to the window with a 24 px margin and rounded-corner mask matching the brand
  card radius.
- Slow typing to about 8–10 characters per second; wait 0.4 s after each action
  before cutting; never let a cursor blink on the loop boundary.
- Use English UI labels (`theme`, `split`) or keep command output as-is. No
  personal paths; use `~` and `demo-host`.
- Check loops frame by frame at the seam, and verify the final file size after
  palette optimization.

---

## 9. Deliverables checklist

- [ ] `bloodtty-1.0-launch-1080p60.mp4` — 72 s master, H.264 High@4.2 or HEVC,
      16–20 Mbps VBR, AAC audio 48 kHz.
- [ ] `bloodtty-1.0-launch-60s-1080p60.mp4` — 60 s cut.
- [ ] `bloodtty-1.0-launch-vertical-1080x1920-45s.mp4` — 9:16 cut.
- [ ] `bloodtty-1.0-launch.srt` (master) and vertical `.srt`.
- [ ] `gif/splits.gif`, `gif/quick-terminal.gif`, `gif/themes.gif` (plus optional
      `palette-splits.gif`, `linux-wayland.gif`, `cli-ssh.gif`) and poster PNGs.
- [ ] End-card frame PNG for press/OG if needed.
- [ ] Verify every on-screen command and version string reads `1.0.0`, and that
      no shot implies an unconfigured default hotkey, Windows support, or a
      package channel that is not live. Official macOS release builds are
      described as signed and notarized; pre-notarization/dev builds are ad-hoc
      signed.
