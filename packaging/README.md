# Packaging and distribution

Bloodtty 1.0 ships for macOS and Linux. This directory documents both release
pipelines; scripts referenced below live under `scripts/` and `packaging/`.

## Linux distribution and packaging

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

### Signing key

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

### Build prerequisites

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

### One-shot release build

```sh
scripts/release-linux-repos.sh \
  --version 1.0.2 \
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

### Hosting layout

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

#### APT

See [`packaging/apt/README.md`](apt/README.md). The static repo
uses a detached clear-signed `InRelease`, `Release.gpg`, `Acquire-By-Hash:
yes`, `Date`/`Valid-Until`, `SHA256`/`SHA512`/`MD5Sum`, an explicit
`Signed-By` keyring, and HTTPS distribution.

#### AppImage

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

#### Flatpak / Flathub

See [`packaging/flatpak/README.md`](flatpak/README.md) and
[`packaging/flathub/README.md`](flathub/README.md). App ID is
`org.bloodtty.Bloodtty`; host the domain verification file at
`https://bloodtty.org/.well-known/org.bloodtty.Bloodtty` (a copy is generated
at `flathub/website/.well-known/org.bloodtty.Bloodtty`). Flathub may also
request a Developer Portal token at
`https://bloodtty.org/.well-known/org.flathub.VerifiedApps.txt`.

#### RPM / COPR

See [`packaging/rpm/README.md`](rpm/README.md).

#### AUR

See [`packaging/aur/README.md`](aur/README.md).

### Verification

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

## macOS packaging, signing, updates, and Homebrew

This directory contains the macOS release tooling around
`scripts/package-mac-release.sh`:

- `scripts/package-mac-release.sh` builds a universal `Bloodtty.app`, signs it
  with a Developer ID Application certificate when one is available, submits
  it for Apple notarization, staples the ticket, verifies the bundle with
  `spctl` and `codesign`, creates the zip and polished DMG, and generates a
  Sparkle 2 `appcast.xml` when an Ed25519 signing key is configured.
- `scripts/notarize-mac.sh` can also be invoked directly for an existing app
  or DMG. Missing credentials cause a warning and skip unless `--require` is
  passed.
- `scripts/make-mac-dmg.sh` builds the versioned-volume DMG with an
  `Applications` symlink, custom background, and a best-effort Finder layout.
  If Finder or AppleScript is unavailable (common on headless CI), it falls
  back to a plain `hdiutil` UDZO image.
- `scripts/generate-sparkle-key.sh` generates an Ed25519 keypair using
  CryptoKit.
- `scripts/make-appcast.sh` signs the release archive and writes
  `appcast.xml` plus optional JSON metadata.
- `scripts/update-homebrew-cask.sh` updates the cask in
  `zaghloulme/homebrew-tap` from a release's `SHA256SUMS.txt`.
- `scripts/test-appcast.sh` exercises key generation, appcast fields, metadata,
  and signature verification (including an independent OpenSSL check when
  OpenSSL 3+ is available).
- `packaging/homebrew/bloodtty.rb` is the cask template.
- `packaging/github-workflows/macos-release.yml` is an optional workflow
  snippet showing secrets, appcast upload, and cask publication.

### Local ad-hoc build

No Apple credentials are required for local or CI smoke builds:

```sh
export PATH="$HOME/.blood/bin:$PATH"
scripts/package-mac-release.sh --version 1.0.2 --out /tmp/bloodtty-dist --no-smoke
```

Without a Developer ID identity or App Store Connect API key, the script keeps
the previous ad-hoc fallback, logs that notarization was skipped, and still
creates the zip and DMG. `codesign --verify --deep --strict` is checked for the
ad-hoc bundle; `spctl`/`stapler` checks only run after notarization.

To force ad-hoc signing on a machine that has a Developer ID certificate:

```sh
scripts/package-mac-release.sh --version 1.0.2 --sign-id - --out /tmp/bloodtty-dist
```

### Signed and notarized build

Prerequisites (external, not stored in the repository):

1. Apple Developer Program membership and a **Developer ID Application**
   certificate with its private key in the login Keychain (or imported into a
   temporary CI keychain from a base64 `.p12` secret).
2. An App Store Connect API key (`.p8`) with **Developer ID** notarization
   access, its Key ID, and its Issuer ID.
3. `APPLE_TEAM_ID` matching the certificate's Team Identifier.
4. Optionally the Ed25519 Sparkle private key for appcast generation.

Environment variables:

| Variable | Purpose |
| --- | --- |
| `BLOODTTY_SIGN_ID` or `--sign-id <identity>` | Explicit Developer ID Application identity; use `-` for ad-hoc |
| `APPLE_TEAM_ID` | Expected Team Identifier (validated against `codesign` output) |
| `APPSTORE_API_KEY_ID` | App Store Connect API Key ID |
| `APPSTORE_API_ISSUER_ID` | App Store Connect API Issuer ID |
| `APPSTORE_API_KEY_PATH` | Path to `AuthKey_<id>.p8` |
| `APPSTORE_API_KEY_BASE64` | Base64 `.p8` contents alternative for CI |
| `SPARKLE_ED25519_PRIVATE_KEY` | Base64 32-byte Ed25519 seed for appcast signing |
| `SPARKLE_ED25519_PRIVATE_KEY_PATH` | Or path to the seed file |
| `SPARKLE_PUBLIC_ED_KEY` | Base64 raw Ed25519 public key embedded as `SUPublicEDKey` |
| `BLOODTTY_FEED_URL` | Override `SUFeedURL` (default GitHub latest `appcast.xml`) |
| `BLOODTTY_RELEASE_BASE_URL` | Override release asset base URL for appcast |

The notarization flow creates a temporary zip of the app, runs
`xcrun notarytool submit --wait`, staples the app with `xcrun stapler staple`,
validates the staple, runs `spctl -a -vv -t exec`, and checks
`codesign --verify --deep --strict`. The DMG is then signed, submitted,
stapled, and checked with `spctl -a -vv -t open --context
context:primary-signature`. Use `--require-notarize` in release CI to fail
instead of falling back when secrets are missing.

GitHub release workflow secrets/variables:

- secrets `MACOS_CERTIFICATE_P12` and `MACOS_CERTIFICATE_PASSWORD` (Developer ID
  Application certificate imported into a temporary keychain), or a runner with
  `BLOODTTY_SIGN_ID` already available
- secret `APPLE_TEAM_ID`
- secrets `APPSTORE_API_KEY_ID`, `APPSTORE_API_ISSUER_ID`,
  `APPSTORE_API_KEY_BASE64` (or `APPSTORE_API_KEY_PATH` if a file is created
  in a prior step)
- secret `SPARKLE_ED25519_PRIVATE_KEY`
- variable `SPARKLE_PUBLIC_ED_KEY`
- secret `HOMEBREW_TAP_TOKEN` (PAT with write access to
  `zaghloulme/homebrew-tap`)

### Sparkle 2 appcast and update checks

Generate an Ed25519 keypair once:

```sh
scripts/generate-sparkle-key.sh --out-dir .sparkle-keys
gh secret set SPARKLE_ED25519_PRIVATE_KEY < .sparkle-keys/sparkle_private_key
gh variable set SPARKLE_PUBLIC_ED_KEY --body "$(tr -d '[:space:]' < .sparkle-keys/sparkle_public_key)"
```

Never commit the private key. Keep a backup in a password manager or GitHub
secret only.

`package-mac-release.sh` automatically embeds `SUFeedURL`,
`SUUpdateChannel`, and `SUPublicEDKey` in `Info.plist`. When
`SPARKLE_ED25519_PRIVATE_KEY` (or `SPARKLE_ED25519_PRIVATE_KEY_PATH`) is set it
also runs:

```sh
scripts/make-appcast.sh \
  --version 1.0.2 --build-number 1 \
  --artifact Bloodtty-1.0.2-macos-universal.zip \
  --private-key .sparkle-keys/sparkle_private_key \
  --base-url https://github.com/zaghloulme/bloodtty/releases/download/v1.0.2 \
  --release-notes-url https://github.com/zaghloulme/bloodtty/releases/tag/v1.0.2 \
  --channel stable --minimum-system-version 15.0 \
  --out appcast.xml --metadata appcast-metadata.json
```

If no key is configured the release script logs a warning and skips appcast
generation. The generated appcast contains `sparkle:version`,
`sparkle:shortVersionString`, `sparkle:minimumSystemVersion`,
`sparkle:channel`, `enclosure url`, `length`, and `sparkle:edSignature`.
Signatures are Ed25519 over the archive bytes and verify with independent
OpenSSL 3 Ed25519 as well as CryptoKit.

`package-mac.sh` downloads Sparkle `2.11.1` (overridable with
`BLOODTTY_SPARKLE_VERSION` or `BLOODTTY_SPARKLE_FRAMEWORK`; cached under
`BLOODTTY_SPARKLE_CACHE` or `~/Library/Caches/bloodtty/Sparkle`) and embeds
`Sparkle.framework` under `Contents/Frameworks`, signing it with the same
identity and hardened runtime as the app. `mac_update.m` loads Sparkle 2 at
runtime when present and uses `SPUStandardUpdaterController`; **Check for
Updates…**, the command palette, the `check_for_updates` action, and automatic
checks all route through it. Info.plist supplies `SUFeedURL`,
`SUUpdateChannel`, `SUEnableAutomaticChecks`, and `SUPublicEDKey`.

If Sparkle cannot be fetched, `package-mac.sh` warns and the app falls back to
its built-in appcast checker. That fallback fetches `SUFeedURL` over HTTPS,
parses the appcast, ignores other channels or incompatible
`minimumSystemVersion` items, compares the version/build against the running
bundle, and reports that Bloodtty is current or shows an alert with an **Open
Release Page** button (`sparkle:releaseNotesLink` or the enclosure URL). It
opens the GitHub release in the default browser so Gatekeeper and the normal
download path remain in control; it does not silently replace a running app.

Release CI requires notarization credentials (`--require-notarize`) and expects
the Sparkle signing key so the appcast generated for the tag matches the
bundled framework.

Run the appcast test with:

```sh
scripts/test-appcast.sh
```

### Homebrew cask and tap

`packaging/homebrew/bloodtty.rb` is the template for
`zaghloulme/homebrew-tap` at `Casks/bloodtty.rb`. Homebrew 7 disables cask
installs that fail Gatekeeper because `--no-quarantine` was removed, so the
update script refuses to publish an unnotarized cask by default:

```sh
# after signed/notarized release assets and SHA256SUMS.txt exist:
scripts/update-homebrew-cask.sh 1.0.2 --notarized --tap-dir ../homebrew-tap --push

# or let the script clone via gh and push a temporary clone:
GH_TOKEN=... scripts/update-homebrew-cask.sh 1.0.2 --notarized --push

# local-only test with a release checksum file:
scripts/update-homebrew-cask.sh 1.0.2 --tap-dir /tmp/tap --checksums /tmp/SHA256SUMS.txt \
  --dmg /tmp/Bloodtty-1.0.2-macos-universal.dmg --allow-unnotarized --no-commit
```

The script fetches `SHA256SUMS.txt` from
`https://github.com/zaghloulme/bloodtty/releases/download/v<version>/SHA256SUMS.txt`,
finds the DMG entry, optionally verifies a local DMG, renders the template,
checks Ruby syntax, commits, and pushes when requested. Release builds are
notarized; pass `--notarized` (or set `BLOODTTY_NOTARIZED=1`) so the cask caveat
records that status. `--allow-unnotarized` is only for local template tests.
The template still warns that Homebrew 7 rejects unsigned casks and points
ad-hoc users to `scripts/install.sh`.

The optional workflow snippet in
`packaging/github-workflows/macos-release.yml` shows the Apple/Sparkle secrets,
appcast artifact upload, checksum generation, and cask update job using
`HOMEBREW_TAP_TOKEN`.

### Install script snippet

The signed/notarized zip remains installable with the existing installer,
which verifies SHA-256 before unpacking and clears any stale quarantine
attribute:

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

Manual verification of downloaded assets:

```sh
shasum -a 256 -c SHA256SUMS.txt
spctl -a -vv -t exec /Applications/Bloodtty.app
```

For a specific local release artifact:

```sh
scripts/install.sh --version 1.0.2 \
  --archive Bloodtty-1.0.2-macos-universal.zip \
  --checksums SHA256SUMS.txt
```
