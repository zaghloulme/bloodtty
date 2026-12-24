# Security

Please report security issues privately using GitHub's
[Report a vulnerability](https://github.com/zaghloulme/bloodtty/security/advisories/new)
feature rather than opening a public issue.

Include the affected version, platform, reproduction steps, and impact. We will
acknowledge reports and coordinate a fix and disclosure.

Bloodtty runs arbitrary local shells and programs by design, and it can connect
to remote terminal sessions through `--ws` or `+ssh`. Release artifacts are
built from tagged source in public CI; always verify `SHA256SUMS.txt` before
installing a manually downloaded build.
