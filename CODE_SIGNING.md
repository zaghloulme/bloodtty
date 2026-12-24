# Code Signing Policy

## macOS

macOS releases are built in the public GitHub Actions workflow from tagged
source in this repository. Release builds use a Developer ID Application
certificate with the hardened runtime, are notarized with Apple's
`notarytool`, and are stapled before publication once the Apple Developer
Program membership is active. Development and pre-notarization builds are
ad-hoc signed and clearly marked as such; when installing an ad-hoc DMG/zip
from a browser, approve it with **Done → System Settings → Privacy & Security →
Open Anyway**.

Auto-updates use Sparkle 2 with an EdDSA-signed `appcast.xml`. The public key
is distributed in the app and on `bloodtty.org/appcast.xml`; the private key
is stored only in GitHub Actions secrets.

Homebrew 7 disables unsigned casks that fail Gatekeeper checks, so the
Homebrew cask is published only for notarized releases.

## Linux

Linux releases are built in the public GitHub Actions workflow from tagged
source. Packages are signed with the Bloodtty archive GPG key:

- **apt:** `InRelease` is clearsigned and `Release.gpg` is detached-signed;
  `Release` carries SHA-256/SHA-512/MD5 checksums, `Valid-Until`, and
  by-hash metadata. Install with the `signed-by` keyring published on
  `https://bloodtty.org/apt-key.gpg`.
- **RPM:** repository metadata is signed with the same GPG key.
- **Flatpak:** repository commits are signed with the Bloodtty OSTree key.
- **AppImage:** releases carry `SHA256SUMS.txt` and AppImageUpdate metadata.
- The bundled `libwgpu_native.so` is the official wgpu-native v29.0.1.1
  release library (see `THIRD_PARTY_NOTICES.md`).

GPG key fingerprint and key rotation details are published at
`https://bloodtty.org/code-signing`.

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
