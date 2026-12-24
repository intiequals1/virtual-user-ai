#!/bin/sh
set -eu
cd "$(dirname "$0")"
OS=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m)
case "$ARCH" in aarch64|arm64) ARCH=arm64;; amd64|x86_64) ARCH=x86_64;; esac
# The launcher itself must not reach outside its install directory.
for D in offline-data offline-pack; do
  if [ -L "$D" ]; then echo "Symbolischer Link nicht erlaubt: $D"; exit 1; fi
done
mkdir -p offline-data/logs
LOG=offline-data/logs/bootstrap.log
printf '%s os=%s architecture=%s launcher=offline\n' "$(date -u +%FT%TZ)" "$OS" "$ARCH" >> "$LOG"
for D in offline-data/knowledge offline-data/models offline-data/temporary "offline-pack/$OS-$ARCH/python/bin" "offline-pack/$OS-$ARCH/llama" offline-pack/models offline-pack/python-packages; do
  if [ ! -d "$D" ]; then
    mkdir -p "$D"
    printf 'created=%s/%s\n' "$PWD" "$D" >> "$LOG"
  fi
done
PY="$PWD/offline-pack/$OS-$ARCH/python/bin/python3"
if [ ! -x "$PY" ]; then
  PY=$(command -v python3 || true)
  # Apple's stub may offer installation of developer tools. Never call it
  # when no selected toolchain is installed.
  if [ "$OS" = darwin ] && [ "$PY" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1; then
    PY=""
  fi
fi
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' >/dev/null 2>&1; then
  printf '%s\n' "Python 3.9+ fehlt" >> offline-data/logs/bootstrap.log
  printf '%s\n' "Python 3.9+ fehlt. Lokales Paket unter offline-pack/$OS-$ARCH/python/bin/python3 bereitstellen." "Keine Downloads oder Systeminstallation ausgeführt."
  exit 1
fi
exec "$PY" -B offline/install.py "$@"
