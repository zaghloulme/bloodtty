# Bloodtty launch film

The 40-second launch film is written in [Blood](https://github.com/anomalyco/blood) for [Bloodshot](https://github.com/anomalyco/bloodshot) 0.1.x — the code-first film studio. The full source is in `bloodtty.blood`: a 60 fps hybrid film with a MetalRT path-traced 3D blood drop open, InkWater / caustic shader backdrops, rendered type with Anton + IBM Plex Mono, GPU pre-comps, screenshots, data charts, and a 20-bar 120 BPM D-minor score synthesized and mastered in Blood.

## Render

Install Bloodshot first (the standalone CLI lands in `~/.local/bin/bloodshot`; a source checkout lives at `~/Projects/bloodshot`):

```sh
curl -fsSL https://anoma.ly/release/bloodshot/cli/stable/install | sh
git clone https://github.com/anomalyco/bloodshot.git ~/Projects/bloodshot
cd ~/Projects/bloodshot && ./scripts/bloodshot setup
```

From this repository:

```sh
BLOODSHOT_REPO=~/Projects/bloodshot scripts/render-launch-film.sh
```

The script copies `video/bloodtty.blood` and the app's canonical logo/screenshot assets into the Bloodshot checkout, compiles the film, renders 1080p60 with MetalRT + OIDN, and encodes the final web deliverable to `assets/video/bloodtty-launch.mp4` plus `bloodtty-launch-poster.png`. It requires `ffmpeg` for the final H.264 delivery encode.

The film's kinetic type intentionally lands hard on the beat, so its dynamic text is excluded from Bloodshot's motion-linter gate with `--no-verify`; all stills, layout, contrast, and audio QA were checked separately.
