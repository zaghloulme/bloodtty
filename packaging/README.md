# Linux distribution and packaging

This directory and the matching `scripts/*` files build the Linux x86_64
distribution set for Bloodtty:

| Artifact | Producer | Output |
| --- | --- | --- |
| Signed apt repository | `scripts/build-apt-repo.sh` | `pool/`, `dists/stable/`, keyring, `bloodtty.sources`, `INSTALL.md`, Cloudflare `_headers` |
| AppImage | `scripts/package-appimage.sh` | AppDir, `.AppImage`, `.updateinfo`, optional `.zsync` |
| Flatpak repo | `scripts/build-flatpak-repo.sh` | signed OSTree repository, `bloodtty.flatpakrepo`, key, `INSTALL.md` |
| Flathub submission | `scripts/submit-flathub.sh` | `org.bloodtty.Bloodtty/` directory, `PR_BODY.md`, website verification file |
| RPM repository | `scripts/build-rpm-repo.sh` | signed RPMs, `repodata/`, `RPM-GPG-KEY-bloodtty`, `bloodtty.repo`, `INSTALL.md` |
| AUR metadata | `scripts/release-linux-repos.sh` | `PKGBUILD` and `.SRCINFO` with release version and sha256 |

The orchestrator `scripts/release-linux-repos.sh` runs all of them from the
Linux release outputs produced by `scripts/package-linux.sh`
(`Bloodtty-<version>-linux-x86_64.tar.gz` and `bloodtty_<version>_amd64.deb`).

## Signing key

The repository scripts use one GPG key supplied from the environment or CI
secrets. They never embed a key in the repository.

```sh
gpg --full-generate-key
gpg --armor --export-secret-keys "$KEY_ID" > linux-signing.asc
gpg --armor --export "$KEY_ID" > bloodtty-public.asc
```

Provide the key to the scripts with one of:

- `RELEASE_GPG_KEY_ID` / `GPG_KEY_ID` plus `RELEASE_GPG_KEY_FILE` / `GPG_KEY_FILE`
  pointing at the ASCII-armored secret key file; or
- `BLOODTTY_GPG_PRIVATE_KEY` / `GPG_PRIVATE_KEY` (or `RELEASE_GPG_KEY`)
  containing the armored secret key text; or
- `GNUPGHOME` pointing at an existing keyring containing the key.
- Passphrase-protected keys: set `RELEASE_GPG_PASSPHRASE` and
  `RELEASE_GPG_PASSPHRASE_ENV=RELEASE_GPG_PASSPHRASE` (or per-tool
  `APT_GPG_PASSPHRASE`, `RPM_GPG_PASSPHRASE`). Use an unprotected signing key
  or a pre-unlocked `gpg-agent` for `flatpak-builder`.

The scripts import the key into a temporary `GNUPGHOME` when no `GNUPGHOME` is
supplied and clean it up on exit.

## Build prerequisites

Ubuntu/Debian build host:

```sh
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  ca-certificates curl gnupg dpkg-dev gzip squashfs-tools zsync \
  rpm rpm-build rpm-sign createrepo-c \
  flatpak flatpak-builder ostree xz-utils
sudo flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
sudo flatpak install -y flathub org.freedesktop.Platform//24.08 org.freedesktop.Sdk//24.08
```

`flatpak-builder`, `flatpak`, `rpmbuild`, `createrepo_c`, `appimagetool`, and
`mksquashfs` are Linux-only tools. Missing required commands fail with a
`missing required command: ...` message. `build-flatpak-repo.sh
--skip-if-missing` exits 0 with a skip message instead.

`package-appimage.sh` looks for `appimagetool` on `PATH` / `APPIMAGETOOL` and
falls back to a cached download from the official AppImage releases into
`APPIMAGE_CACHE_DIR` (default `~/.cache/bloodtty-appimage`). It caches the
type2 runtime there as well. Pass `--no-download` for offline builds and
provide `--appimagetool`/`--runtime-file`, or `--stage-only` to prepare the
AppDir and update metadata without the Linux tooling.

## One-shot release build

```sh
scripts/release-linux-repos.sh \
  --version 1.0.0 \
  --dist target/release \
  --out target/release/linux-repos \
  --key-id "$KEY_ID" \
  --apt-url https://apt.bloodtty.org \
  --rpm-url https://rpm.bloodtty.org \
  --flatpak-url https://flatpak.bloodtty.org \
  --website-url https://bloodtty.org
```

Inputs:

- `--dist <dir>` containing `Bloodtty-<version>-linux-x86_64.tar.gz` and
  `bloodtty_<version>_amd64.deb`, or explicit `--tar` and `--deb`.
- `--version` (default from `package.blood`; leading `v` is stripped).
- Signing key options or environment as described above.
- Optional public URL overrides for the generated install instructions and
  `.repo`/`.flatpakrepo` files.

Outputs under `--out`:

```text
apt/                 signed apt repo; host at https://apt.bloodtty.org
appimage/            Bloodtty-<ver>-x86_64.AppImage, .updateinfo, .zsync when built
flathub/             org.bloodtty.Bloodtty/ submission, PR_BODY.md, website/.well-known/
flatpak/             signed OSTree repo, bloodtty.flatpakrepo, key, INSTALL.md
rpm/                 signed RPM repo, bloodtty.repo, key, INSTALL.md
aur/                 PKGBUILD and .SRCINFO with current pkgver and sha256
SHA256SUMS.txt       checksums of every file under --out
```

By default the script also refreshes `packaging/aur/PKGBUILD`,
`packaging/aur/.SRCINFO`, and `packaging/flatpak/org.bloodtty.Bloodtty.yml`
with the release version and archive sha256. Pass `--no-update-packaging` to
leave the checked-in templates untouched. Use `--skip-apt`,
`--skip-appimage`, `--skip-flatpak`, `--skip-rpm`, or `--skip-aur` to run
individual components on a host that lacks one toolchain.

A standalone GitHub Actions template that consumes the `linux` build artifact
and uploads the generated tree is in
[`packaging/workflows/release-linux.yml`](workflows/release-linux.yml). It is
intentionally outside `.github/workflows`; the main integrator can copy or
call it from the release workflow. Required secrets: `LINUX_GPG_KEY_ID`,
`LINUX_GPG_PRIVATE_KEY` (ASCII-armored secret key), and optionally
`LINUX_GPG_PASSPHRASE`.

## Hosting layout

The repository outputs are static trees with no absolute paths, ready for
Cloudflare Pages or an R2 bucket bound to a custom domain:

| Output | Public URL | Upload root |
| --- | --- | --- |
| `apt/` | `https://apt.bloodtty.org` | contents of `apt/` |
| `rpm/` | `https://rpm.bloodtty.org` | contents of `rpm/` |
| `flatpak/` | `https://flatpak.bloodtty.org` | contents of `flatpak/` |
| `appimage/` | GitHub release assets | upload `*.AppImage`, `*.AppImage.zsync`, `*.updateinfo` |
| `flathub/` | GitHub PR to `flathub/flathub` | `org.bloodtty.Bloodtty/` |
| `flathub/website/.well-known/` | `https://bloodtty.org/.well-known/org.bloodtty.Bloodtty` | website `.well-known/` |

For Cloudflare Pages, `apt/rpm` trees include a `_headers` file with sensible
cache policy for immutable pool objects and short-lived metadata. For R2,
upload the same files at the bucket root and configure the custom domain; set
the equivalent `Cache-Control` metadata on `dists/`, `repodata/`, and
`summary` if desired.

### APT

See [`packaging/apt/README.md`](apt/README.md). The static repo
uses a detached clear-signed `InRelease`, `Release.gpg`, `Acquire-By-Hash:
yes`, `Date`/`Valid-Until`, `SHA256`/`SHA512`/`MD5Sum`, an explicit
`Signed-By` keyring, and HTTPS distribution.

### AppImage

`scripts/package-appimage.sh --tar <tar.gz> --out <dir>` creates
`Bloodtty-<ver>-x86_64.AppImage` with `AppRun` setting
`LD_LIBRARY_PATH`/`BLOODTTY_RESOURCES_DIR`, the bundled
`libwgpu_native.so`, `ghostty_docs.z`, desktop entry, icons, and update info
(default `gh-releases-zsync|zaghloulme|bloodtty|latest|Bloodtty-*-x86_64.AppImage.zsync`).
The update string is embedded by `appimagetool --updateinformation` and
verified with the AppImage `--appimage-updateinformation` runtime option. For
the `.zsync` update file, appimagetool uses `zsyncmake` when installed; if it is
missing, the script falls back to `scripts/make-zsync.py` (pure Python, MD4
control file) so a `.zsync` is still generated. A `.updateinfo` sidecar is
always written as well. Upload the `.AppImage`, `.zsync`, and `.updateinfo` to
the GitHub release so the embedded update information resolves.

### Flatpak / Flathub

See [`packaging/flatpak/README.md`](flatpak/README.md) and
[`packaging/flathub/README.md`](flathub/README.md). App ID is
`org.bloodtty.Bloodtty`; host the domain verification file at
`https://bloodtty.org/.well-known/org.bloodtty.Bloodtty` (a copy is generated
at `flathub/website/.well-known/org.bloodtty.Bloodtty`). Flathub may also
request a Developer Portal token at
`https://bloodtty.org/.well-known/org.flathub.VerifiedApps.txt`.

### RPM / COPR

See [`packaging/rpm/README.md`](rpm/README.md).

### AUR

See [`packaging/aur/README.md`](aur/README.md).

## Verification

```sh
bash -n scripts/*.sh packaging/flatpak/build-module.sh
scripts/test-apt-repo.sh
```

`scripts/test-apt-repo.sh` creates a temporary GPG key and Debian package,
builds the repository with `build-apt-repo.sh`, verifies `InRelease` and
`Release.gpg` with `gpg --verify` using the exported public key, checks that a
tampered `Release` fails verification, and asserts `Packages` fields, checksum
values, `Packages.gz` equality, `Release` metadata (`Date`, `Valid-Until`,
`Acquire-By-Hash: yes`, all checksum sections), and by-hash files. It exits 0
with a `SKIP` message when `gpg` is not installed.

On macOS, syntax checks, the static apt tests when `gpg` is present, and
`package-appimage.sh --stage-only` can be run locally. Flatpak, RPM,
appimagetool, and OSTree builds run on Linux.
