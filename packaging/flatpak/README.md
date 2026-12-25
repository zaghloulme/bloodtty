# Flatpak

The manifest `packaging/flatpak/org.bloodtty.Bloodtty.yml` uses
`org.freedesktop.Platform` 24.08 and app ID `org.bloodtty.Bloodtty`.

The `bloodtty` module downloads the Linux release tar.gz, runs
`build-module.sh`, installs the wrappers, bundles `libwgpu_native.so` and
`ghostty_docs.z`, installs the desktop entry and hicolor icons (renamed to
`org.bloodtty.Bloodtty`), and installs license/doc files. Permissions cover
PTY/host shell, Wayland with X11 fallback, DRM/GPU, home filesystem, host OS
read-only, temporary files, notifications, portals, and Flatpak host spawn.

## Manifest placeholders

The checked-in manifest contains the release archive URL for `1.0.2` and the
placeholder `REPLACE_WITH_BLOODTTY_TARBALL_SHA256`. `scripts/release-linux-repos.sh`
and `scripts/submit-flathub.sh` render the archive URL and sha256 for the
release being packaged. `build-flatpak-repo.sh` refuses to build while the
placeholder is present.

## Build a signed OSTree repository

Prerequisites: `flatpak`, `flatpak-builder`, `gpg`, the freedesktop SDK/runtime,
and a signing key.

```sh
scripts/build-flatpak-repo.sh \
  --manifest target/release/linux-repos/flathub/org.bloodtty.Bloodtty/org.bloodtty.Bloodtty.yml \
  --out target/release/linux-repos/flatpak \
  --key-id "$KEY_ID" \
  --base-url https://flatpak.bloodtty.org
```

Outputs in `--out`: OSTree repo files (`config`, `objects/`, `refs/`,
`summary`, `summary.sig`, static deltas), `bloodtty-flatpak.gpg` /
`bloodtty-flatpak.asc`, `bloodtty.flatpakrepo` (with base64 `GPGKey`),
`INSTALL.md`, and an `INSTALL.md`/`.flatpakrepo` ready to serve at the root of
the configured URL. `build-update-repo` signs the summary and
`build-flatpak-repo.sh` verifies it with `gpg --verify`.

If `flatpak-builder`/`flatpak`/`gpg` are not installed, the script exits 1 with
a `missing required command: ...` message; pass `--skip-if-missing` to exit 0
with a skip message instead.

## Client installation

```sh
flatpak remote-add --if-not-exists bloodtty https://flatpak.bloodtty.org/bloodtty.flatpakrepo
flatpak install bloodtty org.bloodtty.Bloodtty
flatpak run org.bloodtty.Bloodtty
```

## Build from a local checkout

`scripts/submit-flathub.sh` renders the complete submission directory
(`org.bloodtty.Bloodtty.yml`, `build-module.sh`, desktop file, `flathub.json`)
with a concrete release URL and sha256. Point the rendered manifest at
`scripts/build-flatpak-repo.sh --manifest ...`.
