# Code Signing Policy

## macOS

macOS releases are built in the public GitHub Actions workflow from tagged
source in this repository. The release tooling supports Developer ID hardened
runtime signing, Apple notarization with `notarytool`, ticket stapling, DMG
layout polish, a Sparkle-compatible signed `appcast.xml`, and a native
**Check for Updates…** action. At present the bundles are ad-hoc signed and have
not been notarized by Apple, because Apple Developer Program membership is
funded through [sponsorships](SPONSORS.md). The install script downloads over
`curl` (which does not add the quarantine attribute) after verifying SHA-256
and clears any stale quarantine attribute on the installed bundle; manual
browser downloads can be approved in **System Settings → Privacy & Security →
Open Anyway**. Homebrew 7 removed `--no-quarantine` and disables unsigned
casks that fail Gatekeeper checks, so a Homebrew cask will be published after
notarization is available.

Once the Apple Developer Program fee is funded, macOS releases will be signed
with a Developer ID Application certificate, built with the hardened runtime,
notarized with Apple's `notarytool`, and stapled before publication. See
[`packaging/README.md`](packaging/README.md) for the required repository
secrets, Sparkle Ed25519 signing key, appcast generation, and Homebrew tap
update flow.

## Windows

Windows releases are built in the public GitHub Actions workflow from tagged
source in this repository. We intend to apply to the
[SignPath Foundation](https://signpath.org/) for free open-source code signing
after the first public release. When approved:

**Free code signing provided by SignPath.io, certificate by SignPath Foundation.**

Until then Windows binaries are unsigned, and the installer verifies the
SHA-256 checksum from the GitHub release before installing. Do not run a
Windows build whose SHA-256 does not match `SHA256SUMS.txt`.

## Linux

Linux releases are built in the public GitHub Actions workflow from tagged
source. Packages include SHA-256 checksums in `SHA256SUMS.txt` on the GitHub
release page. The bundled `libwgpu_native.so` is the official wgpu-native
v29.0.1.1 release library (see `THIRD_PARTY_NOTICES.md`).

## Team roles

- **Author, committer, reviewer, approver:** Zaghloul
  ([@zaghloulme](https://github.com/zaghloulme))
- All release artifacts are produced only by CI from the tagged commit; no
  local developer build is published as a release.

## Privacy

Bloodtty does not collect telemetry or send data to any server by default.
Network connections are made only when you explicitly use a remote feature
(such as `--ws` or `+ssh`), or when `--cmd`/a shell command you run makes them.
See [`PRIVACY.md`](PRIVACY.md).

## Verification

Every release includes `SHA256SUMS.txt`. On macOS/Linux verify with:

```sh
shasum -a 256 -c SHA256SUMS.txt
```

On Windows verify with `Get-FileHash -Algorithm SHA256 <file>` and compare with
`SHA256SUMS.txt`.
