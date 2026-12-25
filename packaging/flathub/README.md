# Flathub submission (`org.bloodtty.Bloodtty`)

The app ID is `org.bloodtty.Bloodtty`, matching the project domain
`bloodtty.org`. Before or alongside the PR, host the verification file at:

```text
https://bloodtty.org/.well-known/org.bloodtty.Bloodtty
```

The file is included at
`packaging/flathub/website/.well-known/org.bloodtty.Bloodtty` and contains
`org.bloodtty.Bloodtty`. Current Flathub verification may additionally require
a Developer Portal token at
`https://bloodtty.org/.well-known/org.flathub.VerifiedApps.txt` (or a DNS TXT
record); add that token when Flathub requests it.

## Prepare a submission

```sh
scripts/submit-flathub.sh \
  --version 1.0.2 \
  --tar target/release/Bloodtty-1.0.2-linux-x86_64.tar.gz \
  --out target/release/linux-repos/flathub \
  --website-url https://bloodtty.org
```

This writes:

```text
<out>/org.bloodtty.Bloodtty/org.bloodtty.Bloodtty.yml
<out>/org.bloodtty.Bloodtty/build-module.sh
<out>/org.bloodtty.Bloodtty/org.bloodtty.Bloodtty.desktop
<out>/org.bloodtty.Bloodtty/flathub.json
<out>/PR_BODY.md
<out>/website/.well-known/org.bloodtty.Bloodtty
```

The manifest is rendered with the release archive URL and its SHA256;
`flathub.json` sets `only-arches` to `x86_64` because the release binary is
x86_64. Use `--check-domain` to curl the live verification URL and confirm it
contains the app ID.

## Open the pull request

Flathub new-app submissions are pull requests against `flathub/flathub` branch
`new-pr` with a directory named after the app ID.

Automatic flow (requires `gh` and a GitHub fork of `flathub/flathub`):

```sh
scripts/submit-flathub.sh \
  --version 1.0.2 \
  --tar target/release/Bloodtty-1.0.2-linux-x86_64.tar.gz \
  --check-domain \
  --fork your-github-user \
  --open-pr
```

The script clones your fork, fetches `upstream/new-pr`, creates branch
`org.bloodtty.Bloodtty`, copies the rendered submission directory, commits,
pushes the branch, and creates the PR with `PR_BODY.md`.

Manual flow:

```sh
git clone https://github.com/<you>/flathub.git
cd flathub
git remote add upstream https://github.com/flathub/flathub.git
git fetch upstream new-pr
git checkout -b org.bloodtty.Bloodtty upstream/new-pr
cp -R <out>/org.bloodtty.Bloodtty ./org.bloodtty.Bloodtty
git add org.bloodtty.Bloodtty
git commit -m "Add org.bloodtty.Bloodtty"
git push origin org.bloodtty.Bloodtty
gh pr create --repo flathub/flathub --base new-pr \
  --head <you>:org.bloodtty.Bloodtty \
  --title "Add org.bloodtty.Bloodtty" \
  --body-file <out>/PR_BODY.md
```

You can also pass `--flathub-dir <existing-fork-clone> --push --open-pr` to
reuse an existing checkout. `--dry-run` prints the planned push/PR actions
without modifying a checkout.

## Review checklist

- App ID `org.bloodtty.Bloodtty` and domain verification file at
  `https://bloodtty.org/.well-known/org.bloodtty.Bloodtty`.
- `x86_64`-only manifest with freedesktop 24.08 runtime.
- Desktop file, icon names, and app ID match.
- Permissions are limited to PTY/host shell, Wayland/X11 fallback, DRM,
  home filesystem, host OS read-only, notifications, portals, and
  `org.freedesktop.Flatpak`.
- Bundled `libwgpu_native.so`, `ghostty_docs.z`, licenses, and notices.
- License is MIT; upstream is `https://github.com/zaghloulme/bloodtty`.
