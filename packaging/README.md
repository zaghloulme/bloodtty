# macOS packaging, signing, updates, and Homebrew

This directory contains the macOS v1.0 release tooling around
`scripts/package-mac-release.sh`:

- `scripts/package-mac-release.sh` builds a universal `Bloodtty.app`, signs it
  with a Developer ID Application certificate when one is available, submits
  it for Apple notarization, staples the ticket, verifies the bundle with
  `spctl` and `codesign`, creates the zip and polished DMG, and generates a
  Sparkle 2-compatible `appcast.xml` when an Ed25519 signing key is configured.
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

## Local ad-hoc build

No Apple credentials are required for local or CI smoke builds:

```sh
export PATH="$HOME/.blood/bin:$PATH"
scripts/package-mac-release.sh --version 0.1.0 --out /tmp/bloodtty-dist --no-smoke
```

Without a Developer ID identity or App Store Connect API key, the script keeps
the previous ad-hoc fallback, logs that notarization was skipped, and still
creates the zip and DMG. `codesign --verify --deep --strict` is checked for the
ad-hoc bundle; `spctl`/`stapler` checks only run after notarization.

To force ad-hoc signing on a machine that has a Developer ID certificate:

```sh
scripts/package-mac-release.sh --version 0.1.0 --sign-id - --out /tmp/bloodtty-dist
```

## Signed and notarized build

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

- secret `BLOODTTY_SIGN_ID` or imported certificate + keychain step
- secret `APPLE_TEAM_ID`
- secrets `APPSTORE_API_KEY_ID`, `APPSTORE_API_ISSUER_ID`,
  `APPSTORE_API_KEY_BASE64` (or `APPSTORE_API_KEY_PATH` if a file is created
  in a prior step)
- secret `SPARKLE_ED25519_PRIVATE_KEY`
- variable `SPARKLE_PUBLIC_ED_KEY`
- secret `HOMEBREW_TAP_TOKEN` (PAT with write access to
  `zaghloulme/homebrew-tap`)

## Sparkle 2-compatible appcast and update check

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
  --version 0.1.0 --build-number 1 \
  --artifact Bloodtty-0.1.0-macos-universal.zip \
  --private-key .sparkle-keys/sparkle_private_key \
  --base-url https://github.com/zaghloulme/bloodtty/releases/download/v0.1.0 \
  --release-notes-url https://github.com/zaghloulme/bloodtty/releases/tag/v0.1.0 \
  --channel stable --minimum-system-version 15.0 \
  --out appcast.xml --metadata appcast-metadata.json
```

If no key is configured the release script logs a warning and skips appcast
generation. The generated appcast contains `sparkle:version`,
`sparkle:shortVersionString`, `sparkle:minimumSystemVersion`,
`sparkle:channel`, `enclosure url`, `length`, and `sparkle:edSignature`.
Signatures are Ed25519 over the archive bytes and verify with independent
OpenSSL 3 Ed25519 as well as CryptoKit.

The app bundle includes a lightweight native update checker. It is available
from the macOS App menu (**Check for Updates…**), the command palette, or the
existing `check_for_updates` action. It fetches `SUFeedURL` over HTTPS, parses
the appcast, ignores other channels or incompatible `minimumSystemVersion`
items, compares the version/build against the running bundle, and either
reports that Bloodtty is current or shows an alert with an **Open Release
Page** button (`sparkle:releaseNotesLink` or the enclosure URL). It opens the
GitHub release in the default browser so Gatekeeper and the normal download
path remain in control; it does not silently replace a running app or bypass
Gatekeeper on ad-hoc builds.

The same signed appcast and `SUPublicEDKey` layout is compatible with the
Sparkle 2 framework if it is embedded later (for example by vendoring Sparkle
and adding it under `Contents/Frameworks`); the built-in checker is used now
so ad-hoc/not-yet-notarized builds work without XPC helpers or a Swift runtime
in the bundle.

Run the appcast test with:

```sh
scripts/test-appcast.sh
```

## Homebrew cask and tap

`packaging/homebrew/bloodtty.rb` is the template for
`zaghloulme/homebrew-tap` at `Casks/bloodtty.rb`. Homebrew 7 disables cask
installs that fail Gatekeeper because `--no-quarantine` was removed, so the
update script refuses to publish an unnotarized cask by default:

```sh
# after signed/notarized release assets and SHA256SUMS.txt exist:
scripts/update-homebrew-cask.sh 0.1.0 --notarized --tap-dir ../homebrew-tap --push

# or let the script clone via gh and push a temporary clone:
GH_TOKEN=... scripts/update-homebrew-cask.sh 0.1.0 --notarized --push

# local-only test with a release checksum file:
scripts/update-homebrew-cask.sh 0.1.0 --tap-dir /tmp/tap --checksums /tmp/SHA256SUMS.txt \
  --dmg /tmp/Bloodtty-0.1.0-macos-universal.dmg --allow-unnotarized --no-commit
```

The script fetches `SHA256SUMS.txt` from
`https://github.com/zaghloulme/bloodtty/releases/download/v<version>/SHA256SUMS.txt`,
finds the DMG entry, optionally verifies a local DMG, renders the template,
checks Ruby syntax, commits, and pushes when requested. Once notarization is
active, use `--notarized` (and `BLOODTTY_NOTARIZED=1` if desired) so the cask
caveat notes the notarized status. The template still warns that Homebrew 7
rejects unsigned casks and points ad-hoc users to `scripts/install.sh`.

The optional workflow snippet in
`packaging/github-workflows/macos-release.yml` shows the Apple/Sparkle secrets,
appcast artifact upload, checksum generation, and cask update job using
`HOMEBREW_TAP_TOKEN`.

## Install script snippet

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
scripts/install.sh --version 0.1.0 \
  --archive Bloodtty-0.1.0-macos-universal.zip \
  --checksums SHA256SUMS.txt
```
