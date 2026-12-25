#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"

die() {
  printf 'test-apt-repo.sh: %s\n' "$*" >&2
  exit 1
}

if ! command -v gpg >/dev/null 2>&1; then
  printf 'test-apt-repo.sh: SKIP: gpg not installed (install gnupg to test signed apt repositories)\n'
  exit 0
fi
command -v python3 >/dev/null 2>&1 || die "missing required command: python3"
command -v gzip >/dev/null 2>&1 || die "missing required command: gzip"
command -v cmp >/dev/null 2>&1 || die "missing required command: cmp"

hash_file() {
  local algo="$1" file="$2"
  case "$algo" in
    md5)
      if command -v md5sum >/dev/null 2>&1; then md5sum "$file" | awk '{print $1}'
      elif command -v md5 >/dev/null 2>&1; then md5 -q "$file"
      else openssl dgst -md5 "$file" | awk '{print $NF}'
      fi
      ;;
    sha256)
      if command -v sha256sum >/dev/null 2>&1; then sha256sum "$file" | awk '{print $1}'
      elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$file" | awk '{print $1}'
      else openssl dgst -sha256 "$file" | awk '{print $NF}'
      fi
      ;;
    sha512)
      if command -v sha512sum >/dev/null 2>&1; then sha512sum "$file" | awk '{print $1}'
      elif command -v shasum >/dev/null 2>&1; then shasum -a 512 "$file" | awk '{print $1}'
      else openssl dgst -sha512 "$file" | awk '{print $NF}'
      fi
      ;;
    *) die "unsupported hash algorithm: $algo" ;;
  esac
}

TMP="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-apt-test.XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

export GNUPGHOME="$TMP/gnupg"
mkdir -m 700 "$GNUPGHOME"
cat > "$TMP/key.conf" <<'EOF'
%no-protection
Key-Type: RSA
Key-Length: 2048
Key-Usage: sign
Name-Real: Bloodtty APT Test
Name-Email: apt-test@bloodtty.invalid
Expire-Date: 0
%commit
EOF
gpg --batch --quiet --gen-key "$TMP/key.conf" >/dev/null 2>&1 || die "failed to generate temporary GPG key"
KEY_ID="$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1 == "fpr" { print $10; exit }')"
[[ -n "$KEY_ID" ]] || die "failed to read temporary GPG key fingerprint"

VERSION="0.1.0"
mkdir -p "$TMP/dist"
DEB="$TMP/dist/bloodtty_${VERSION}_amd64.deb"
python3 - "$DEB" "$VERSION" <<'PY'
import io
import sys
import tarfile

out, version = sys.argv[1], sys.argv[2]
control = (
    "Package: bloodtty\n"
    f"Version: {version}\n"
    "Architecture: amd64\n"
    "Maintainer: Bloodtty Test <test@bloodtty.invalid>\n"
    "Installed-Size: 1\n"
    "Section: x11\n"
    "Priority: optional\n"
    "Description: test package\n"
    " Long description line.\n"
)


def tar_gz(name, data):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo(name)
        info.size = len(data)
        info.mode = 0o644
        info.mtime = 0
        tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


members = [
    ("debian-binary", b"2.0\n"),
    ("control.tar.gz", tar_gz("./control", control.encode())),
    ("data.tar.gz", tar_gz("./usr/share/doc/bloodtty/README", b"test\n")),
]
with open(out, "wb") as f:
    f.write(b"!<arch>\n")
    for name, data in members:
        header = f"{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}`\n"
        f.write(header.encode())
        f.write(data)
        if len(data) % 2:
            f.write(b"\n")
PY

REPO="$TMP/repo"
BASE_URL="https://apt.example.invalid"
"$SCRIPT_DIR/build-apt-repo.sh" \
  --deb "$DEB" \
  --out "$REPO" \
  --key-id "$KEY_ID" \
  --gnupghome "$GNUPGHOME" \
  --base-url "$BASE_URL" \
  --valid-days 7

mkdir -m 700 "$TMP/verify-gnupg"
GNUPGHOME="$TMP/verify-gnupg" gpg --batch --quiet --import "$REPO/bloodtty-archive-keyring.gpg" >/dev/null 2>&1 || die "exported public key could not be imported"
GNUPGHOME="$TMP/verify-gnupg" gpg --batch --verify "$REPO/dists/stable/InRelease" >/dev/null 2>&1 || die "InRelease signature verification failed"
GNUPGHOME="$TMP/verify-gnupg" gpg --batch --verify "$REPO/dists/stable/Release.gpg" "$REPO/dists/stable/Release" >/dev/null 2>&1 || die "Release.gpg signature verification failed"

cp "$REPO/dists/stable/Release" "$TMP/Release.tampered"
printf '\n' >> "$TMP/Release.tampered"
if GNUPGHOME="$TMP/verify-gnupg" gpg --batch --verify "$REPO/dists/stable/Release.gpg" "$TMP/Release.tampered" >/dev/null 2>&1; then
  die "tampered Release unexpectedly verified"
fi

[[ -s "$REPO/bloodtty-archive-keyring.asc" ]] || die "missing armored public key export"
[[ -s "$REPO/bloodtty-archive-keyring.gpg" ]] || die "missing binary public key export"
[[ -s "$REPO/bloodtty.gpg" ]] || die "missing bloodtty.gpg alias"
[[ -s "$REPO/bloodtty.asc" ]] || die "missing bloodtty.asc alias"

PKG="$REPO/dists/stable/main/binary-amd64/Packages"
GZ="$REPO/dists/stable/main/binary-amd64/Packages.gz"
[[ -s "$PKG" ]] || die "missing Packages"
[[ -s "$GZ" ]] || die "missing Packages.gz"
gzip -dc "$GZ" | cmp -s - "$PKG" || die "Packages.gz does not match Packages"

field() {
  local file="$1" key="$2"
  awk -v key="$key" '
    index($0, key ": ") == 1 {
      print substr($0, length(key) + 3)
      exit
    }
  ' "$file"
}

DEB_REL="pool/main/b/bloodtty/bloodtty_${VERSION}_amd64.deb"
[[ -f "$REPO/$DEB_REL" ]] || die "package missing from pool: $DEB_REL"
[[ "$(field "$PKG" Package)" == "bloodtty" ]] || die "Packages Package field mismatch"
[[ "$(field "$PKG" Version)" == "$VERSION" ]] || die "Packages Version field mismatch"
[[ "$(field "$PKG" Architecture)" == "amd64" ]] || die "Packages Architecture field mismatch"
[[ "$(field "$PKG" Filename)" == "$DEB_REL" ]] || die "Packages Filename field mismatch"
[[ "$(field "$PKG" Size)" == "$(wc -c < "$REPO/$DEB_REL" | tr -d ' ')" ]] || die "Packages Size field mismatch"
[[ "$(field "$PKG" MD5sum)" == "$(hash_file md5 "$DEB")" ]] || die "Packages MD5sum field mismatch"
[[ "$(field "$PKG" SHA256)" == "$(hash_file sha256 "$DEB")" ]] || die "Packages SHA256 field mismatch"
[[ "$(field "$PKG" SHA512)" == "$(hash_file sha512 "$DEB")" ]] || die "Packages SHA512 field mismatch"
[[ "$(field "$PKG" Description)" == "test package" ]] || die "Packages Description field mismatch"
grep -q '^ Long description line\.$' "$PKG" || die "multiline Description lost from Packages"

RELEASE="$REPO/dists/stable/Release"
grep -q '^Suite: stable$' "$RELEASE" || die "Release missing Suite"
grep -q '^Codename: stable$' "$RELEASE" || die "Release missing Codename"
grep -q '^Architectures: amd64$' "$RELEASE" || die "Release missing Architectures"
grep -q '^Components: main$' "$RELEASE" || die "Release missing Components"
grep -q '^Acquire-By-Hash: yes$' "$RELEASE" || die "Release missing Acquire-By-Hash"
grep -q '^Date: ' "$RELEASE" || die "Release missing Date"
grep -q '^Valid-Until: ' "$RELEASE" || die "Release missing Valid-Until"
grep -q '^MD5Sum:$' "$RELEASE" || die "Release missing MD5Sum"
grep -q '^SHA256:$' "$RELEASE" || die "Release missing SHA256"
grep -q '^SHA512:$' "$RELEASE" || die "Release missing SHA512"
grep -Eq '^ [0-9a-f]{32} [0-9]+ main/binary-amd64/Packages$' "$RELEASE" || die "Release checksum lines must be space-indented"

for name in Packages Packages.gz; do
  rel="main/binary-amd64/$name"
  abs="$REPO/dists/stable/$rel"
  grep -q " $(wc -c < "$abs" | tr -d ' ') $rel\$" "$RELEASE" || die "Release size entry missing for $name"
  grep -q "$(hash_file md5 "$abs") .* $rel\$" "$RELEASE" || die "Release MD5Sum mismatch for $name"
  grep -q "$(hash_file sha256 "$abs") .* $rel\$" "$RELEASE" || die "Release SHA256 mismatch for $name"
  grep -q "$(hash_file sha512 "$abs") .* $rel\$" "$RELEASE" || die "Release SHA512 mismatch for $name"
  cmp -s "$abs" "$REPO/dists/stable/main/binary-amd64/by-hash/SHA256/$(hash_file sha256 "$abs")" || die "SHA256 by-hash missing for $name"
  cmp -s "$abs" "$REPO/dists/stable/main/binary-amd64/by-hash/SHA512/$(hash_file sha512 "$abs")" || die "SHA512 by-hash missing for $name"
  cmp -s "$abs" "$REPO/dists/stable/main/binary-amd64/by-hash/MD5Sum/$(hash_file md5 "$abs")" || die "MD5Sum by-hash missing for $name"
done

grep -q "^URIs: $BASE_URL\$" "$REPO/bloodtty.sources" || die "bloodtty.sources URI mismatch"
grep -q '^Signed-By: /etc/apt/keyrings/bloodtty-archive-keyring.gpg$' "$REPO/bloodtty.sources" || die "bloodtty.sources Signed-By missing"
grep -q 'apt install bloodtty' "$REPO/INSTALL.md" || die "INSTALL.md missing install instructions"
[[ -s "$REPO/_headers" ]] || die "missing Cloudflare Pages _headers"

printf 'test-apt-repo.sh: PASS (InRelease, Release.gpg, Packages fields, by-hash)\n'
