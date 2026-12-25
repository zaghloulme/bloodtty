# Signed apt repository

`scripts/build-apt-repo.sh` builds a static Debian repository following the
signing-apt-repo recommendations:

- repository metadata is clear-signed as `dists/stable/InRelease` and detached
  signed as `dists/stable/Release.gpg`;
- `Release` includes `Date`, `Valid-Until`, `Acquire-By-Hash: yes`, and
  `MD5Sum`, `SHA256`, and `SHA512` sections for `Packages` and `Packages.gz`;
- `main/binary-amd64/by-hash/{MD5Sum,SHA256,SHA512}/<hash>` files are generated
  for both index files;
- the public key is exported as both `bloodtty-archive-keyring.gpg` and
  `bloodtty.gpg` (binary), plus `bloodtty-archive-keyring.asc` and
  `bloodtty.asc` (ASCII-armored);
- generated `bloodtty.sources` uses deb822 `Signed-By:` with a dedicated
  keyring path and HTTPS;
- `INSTALL.md` documents installation and the key fingerprint.

## Usage

```sh
scripts/build-apt-repo.sh \
  --deb target/release/bloodtty_1.0.1_amd64.deb \
  --out dist/apt \
  --key-id "$KEY_ID" \
  --base-url https://apt.bloodtty.org
```

Inputs may be supplied with repeatable `--deb <file>`, `--release-dir <dir>`,
or positional `.deb` paths. Key inputs come from `--key-id`/`--key-file` or
`APT_GPG_KEY_ID`, `APT_GPG_KEY_FILE`, `APT_GPG_KEY` (armored secret key text),
and `GNUPGHOME`. Use `--passphrase-env <VAR>` for a passphrase-protected key.
`--valid-days` controls the `Valid-Until` window and `SOURCE_DATE_EPOCH`
controls reproducible `Date`/`Valid-Until` values.

The repository layout is:

```text
pool/main/b/bloodtty/bloodtty_<ver>_amd64.deb
dists/stable/Release
dists/stable/Release.gpg
dists/stable/InRelease
dists/stable/main/binary-amd64/Packages
dists/stable/main/binary-amd64/Packages.gz
dists/stable/main/binary-amd64/by-hash/...
bloodtty-archive-keyring.gpg
bloodtty-archive-keyring.asc
bloodtty.gpg
bloodtty.asc
bloodtty.sources
INSTALL.md
_headers
```

`_headers` is ready for Cloudflare Pages. For Cloudflare R2, upload the same
directory contents to the bucket root and serve them at the configured
`--base-url`.

## Client installation snippet

```sh
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://apt.bloodtty.org/bloodtty-archive-keyring.gpg \
  | sudo tee /etc/apt/keyrings/bloodtty-archive-keyring.gpg >/dev/null
sudo curl -fsSL https://apt.bloodtty.org/bloodtty.sources \
  -o /etc/apt/sources.list.d/bloodtty.sources
sudo apt update
sudo apt install bloodtty
```

## Test

```sh
scripts/test-apt-repo.sh
```

The test creates a temporary signing key, a minimal `.deb`, builds the repo,
verifies `InRelease` and `Release.gpg` with the exported key, rejects a
tampered `Release`, and checks `Packages`, checksums, `Release` fields, and
by-hash files.
