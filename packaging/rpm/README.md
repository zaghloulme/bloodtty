# RPM repository and COPR

`packaging/rpm/bloodtty.spec` packages the staged Linux release tar.gz. It
installs the CLI and GUI binaries under `%{_libdir}/bloodtty/libexec`, bundles
`libwgpu_native.so` and `ghostty_docs.z`, installs wrappers in
`%{_bindir}`, the desktop entry, hicolor icons, licenses, and docs. The spec
version defaults to `0.1.0` and can be overridden with
`--define "bloodtty_version <ver>"`.

## Build a signed RPM repository

Prerequisites on Fedora/RHEL/Ubuntu: `rpmbuild` (`rpm-build`), `rpmsign`
(`rpm-sign`) or `rpm`, `createrepo_c`, and `gnupg`.

```sh
scripts/build-rpm-repo.sh \
  --tar target/release/Bloodtty-1.0.0-linux-x86_64.tar.gz \
  --version 1.0.0 \
  --out dist/rpm \
  --key-id "$KEY_ID" \
  --base-url https://rpm.bloodtty.org
```

The script:

- builds the RPM with `rpmbuild -bb` using the spec;
- signs RPMs with `rpmsign --addsign` (or `rpm --addsign`);
- generates repodata with `createrepo_c --checksum sha256 --database`;
- signs `repodata/repomd.xml` as `repodata/repomd.xml.asc` and verifies it;
- exports `RPM-GPG-KEY-bloodtty` (armored) and `.gpg` (binary), copies the
  armored key to `repodata/repomd.xml.key`;
- writes `bloodtty.repo` with `gpgcheck=1` and `repo_gpgcheck=1`, plus
  `INSTALL.md` and a Cloudflare `_headers` file.

Pass `--rpm <file>` (repeatable) to publish existing RPMs without `rpmbuild`,
or `--skip-rpm-sign` for testing (repodata is still signed). Missing
`rpmbuild`, `createrepo_c`/`createrepo`, or `rpmsign` produce a clear
`missing required command` error.

Client use:

```sh
sudo curl -fsSL https://rpm.bloodtty.org/bloodtty.repo -o /etc/yum.repos.d/bloodtty.repo
sudo dnf install bloodtty
```

## COPR

COPR builds from a spec plus sources. Build an SRPM locally from the release
tarball, then submit it to COPR:

```sh
rpmbuild -bs packaging/rpm/bloodtty.spec \
  --define "_sourcedir $PWD/target/release" \
  --define "_srcrpmdir $PWD/target/release" \
  --define "bloodtty_version 1.0.0"
```

`target/release` must contain
`Bloodtty-1.0.0-linux-x86_64.tar.gz` (the `Source0:` name expected by the
spec).

Create the COPR project (or use the web UI at https://copr.fedorainfracloud.org/):

```sh
copr-cli create bloodtty \
  --chroot fedora-41-x86_64 \
  --chroot fedora-42-x86_64 \
  --chroot epel-9-x86_64 \
  --description "Bloodtty terminal emulator"
copr-cli build bloodtty target/release/bloodtty-1.0.0-1.src.rpm
```

For a custom SCM/COPR build, add `packaging/rpm/bloodtty.spec` and make the
release tarball available as a source during the SRPM build, or point COPR at
the uploaded SRPM produced above. Enable the repository on Fedora with:

```sh
sudo dnf copr enable <your-copr-user>/bloodtty
sudo dnf install bloodtty
```
