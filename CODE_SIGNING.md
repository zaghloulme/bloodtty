# Code Signing Policy

## macOS

macOS releases are built in the public GitHub Actions workflow from tagged
source in this repository. The release tooling supports Developer ID
hardened-runtime signing with a secure timestamp, Apple notarization with
`notarytool`, ticket stapling, a polished DMG, a Sparkle 2-compatible signed
`appcast.xml`, a native **Check for Updates…** action, and Homebrew cask
publication. At present the bundles are ad-hoc signed and have not been
notarized by Apple, because Apple Developer Program membership is funded
through [sponsorships](SPONSORS.md). Development and pre-notarization builds
are clearly marked as such; when installing an ad-hoc DMG/zip from a browser,
approve it with **Done → System Settings → Privacy & Security → Open Anyway**.

The install script downloads over `curl` (which does not add the quarantine
attribute) after verifying SHA-256 and clears any stale quarantine attribute on
the installed bundle. Homebrew 7 removed `--no-quarantine` and disables
unsigned casks that fail Gatekeeper checks, so a Homebrew cask is published
only for notarized releases.

Update checks use a Sparkle 2-compatible EdDSA-signed `appcast.xml`. The public
key is distributed in the app and the feed is served from
`bloodtty.org/appcast.xml` (redirecting to the latest signed release asset);
the private key is stored only in GitHub Actions secrets. Automatic checks are
enabled by default and can be disabled in Settings → Behavior or with
`auto-update = "off"`.

Once the Apple Developer Program fee is funded, macOS releases are signed with
a Developer ID Application certificate, built with the hardened runtime,
notarized with Apple's `notarytool`, and stapled before publication. See
[`packaging/README.md`](packaging/README.md) for the required repository
secrets, Sparkle Ed25519 signing key, appcast generation, and Homebrew tap
update flow.

## Linux

Linux releases are built in the public GitHub Actions workflow from tagged
source. Packages are signed with the Bloodtty archive GPG key:

- **apt:** `InRelease` is clearsigned and `Release.gpg` is detached-signed;
  `Release` carries SHA-256/SHA-512/MD5 checksums, `Valid-Until`, and
  by-hash metadata. Install with the `signed-by` keyring published on
  `https://apt.bloodtty.org/bloodtty-archive-keyring.gpg`.
- **RPM:** repository metadata is signed with the same GPG key.
- **Flatpak:** repository commits are signed with the Bloodtty OSTree key.
- **AppImage:** releases carry `SHA256SUMS.txt` and AppImageUpdate metadata.
- The bundled `libwgpu_native.so` is the official wgpu-native v29.0.1.1
  release library (see `THIRD_PARTY_NOTICES.md`).

**Release key fingerprint:** `2CA9 7FB1 7360 5784 4C72  6095 1E50 C352 5690 6D88`

Public key downloads:
- apt keyring: `https://bloodtty.org/bloodtty-archive-keyring.gpg` / `.asc`
- RPM key: `https://bloodtty.org/RPM-GPG-KEY-bloodtty`
- Flatpak OSTree key: `https://bloodtty.org/bloodtty-flatpak.asc` / `.gpg`

The key is imported into GitHub Actions from the `LINUX_GPG_PRIVATE_KEY`
secret; the private key is never committed. The same key signing policy and
rotation details are published at `https://bloodtty.org/code-signing`.

## Artifact provenance

- All release artifacts are produced only by CI from the tagged commit; no
  local developer build is published as a release.
- Every release includes `SHA256SUMS.txt`.
- Verify checksums on macOS/Linux with `shasum -a 256 -c SHA256SUMS.txt`.
- Verify apt metadata with `gpg --verify InRelease` or by using `apt update`
  with the published keyring.
- Continuous update: `apt`, Flatpak, and Sparkle check the signed metadata on
  their configured schedule; update checks can be disabled in Settings.

## Team roles

- **Author, committer, reviewer, approver:** Zaghloul
  ([@zaghloulme](https://github.com/zaghloulme))

## Privacy

Bloodtty does not collect telemetry or send data to any analytics service.
See [`PRIVACY.md`](PRIVACY.md).
