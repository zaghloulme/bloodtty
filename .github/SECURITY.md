# Security Policy

## Supported versions

Security fixes are provided for the latest released version of Bloodtty for macOS 15+.

## Reporting a vulnerability

Please report security issues privately through GitHub's private vulnerability reporting:

https://github.com/zaghloulme/bloodtty/security/advisories/new

Do not open a public issue for a vulnerability. Include:

- affected Bloodtty version (`bloodtty +version`)
- macOS version and architecture
- reproduction steps or a proof of concept
- potential impact

Release artifacts are Developer ID signed, hardened-runtime, notarized and stapled, with `SHA256SUMS.txt` and an EdDSA-signed Sparkle update feed. If you suspect an artifact verification issue, include the exact filename and SHA-256 result.
