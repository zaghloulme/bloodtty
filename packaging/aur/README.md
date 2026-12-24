# Arch User Repository (AUR)

`packaging/aur/PKGBUILD` installs the staged Linux release tar.gz under
`/usr/lib/bloodtty` with wrappers in `/usr/bin`, a desktop entry, hicolor
icons, licenses, and docs. `packaging/aur/.SRCINFO` is the matching AUR
metadata template.

Both files contain `pkgver=1.0.0`/`pkgver = 1.0.0` and the placeholder
`REPLACE_WITH_BLOODTTY_TARBALL_SHA256`. They are refreshed with the release
version and the SHA256 of `Bloodtty-<version>-linux-x86_64.tar.gz` by:

```sh
scripts/release-linux-repos.sh --version 1.0.0 --dist target/release
```

The rendered copies are written to `<out>/aur/PKGBUILD` and
`<out>/aur/.SRCINFO`; by default the checked-in files are updated too. Use
`--no-update-packaging` to skip rewriting the sources, or `--skip-aur` to skip
AUR metadata.

## Local validation

On Arch Linux:

```sh
cd packaging/aur
makepkg --printsrcinfo
makepkg --verifysource
makepkg -si
```

`makepkg --printsrcinfo` should match `.SRCINFO` (modulo formatting) after
replacing the placeholder with the real sha256.

## Publishing to AUR

```sh
git clone ssh://aur@aur.archlinux.org/bloodtty.git aur-bloodtty
cp packaging/aur/PKGBUILD packaging/aur/.SRCINFO aur-bloodtty/
cd aur-bloodtty
git add PKGBUILD .SRCINFO
git commit -m "Update bloodtty to 1.0.0"
git push
```

Dependencies are glibc, gcc-libs, wayland, libxkbcommon, libxcb, fontconfig,
freetype2, harfbuzz, dbus, and vulkan-icd-loader, with optional Vulkan driver
packages. The package is x86_64 only.
