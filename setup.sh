#!/usr/bin/env bash
# Sets up the project on macOS and Linux: bash setup.sh
# In Git Bash on Windows it hands over to scripts/setup.ps1.
# Safe to run again: it continues where it stopped and keeps agent/.env.

[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    export SETUP_FROM_BASH=1
    exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1
    ;;
esac

VENV_PYTHON=.venv/bin/python
export UV_INSTALL_DIR="${UV_INSTALL_DIR:-$HOME/.local/bin}"
# Covers a uv installed moments ago that this terminal cannot see yet.
export PATH="$PATH:$UV_INSTALL_DIR"
# Copying also works when the project and the cache are on different disks.
export UV_LINK_MODE=copy
# Be patient and gentle with slow or shared Wi-Fi.
export UV_HTTP_TIMEOUT=300 UV_CONCURRENT_DOWNLOADS=8

step() { printf '\n\033[36m%s\033[0m\n' "$1"; }

fail() {
  printf '\n\033[31mSETUP GAGAL: %s\033[0m\n' "$1" >&2
  echo "Aman untuk menjalankan setup lagi. Kalau tetap gagal, foto layar ini untuk mentor:" >&2
  echo "  $(uname -srm), waktu laptop $(date '+%Y-%m-%d %H:%M')" >&2
  echo "  uv: $(command -v uv || echo 'belum ada')" >&2
  echo "  folder: $PWD" >&2
  exit 1
}

retry() {
  local attempt
  for attempt in 1 2 3; do
    "$@" && return 0
    # Campus networks and antivirus may use their own certificates.
    export UV_NATIVE_TLS=1 UV_SYSTEM_CERTS=1
    if [ "$attempt" -lt 3 ]; then
      echo "Belum berhasil, mencoba lagi ($((attempt + 1))/3)..."
      sleep $((3 * attempt))
    fi
  done
  return 1
}

install_uv() {
  if command -v curl >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- https://astral.sh/uv/install.sh | sh
  else
    fail "curl belum ada. Pasang dulu (contoh: sudo apt install curl) lalu ulangi."
  fi
}

# Empty when .venv is missing, broken, or copied from another computer.
VENV_VERSION="$("$VENV_PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || true)"

step "[1/5] Memeriksa laptop dan uv"
[ -f requirements.txt ] || fail "File project tidak lengkap. Ekstrak ulang ZIP atau clone ulang repo."
[ -w . ] || fail "Folder ini tidak bisa ditulisi. Pindahkan folder project ke folder home lalu ulangi."
if [ ! -x "$VENV_PYTHON" ]; then
  FREE_MB="$(df -Pk . | awk 'NR == 2 { print int($4 / 1024) }')"
  [ "$FREE_MB" -ge 1024 ] || fail "Sisa ruang hanya $FREE_MB MB. Kosongkan sampai minimal 1 GB lalu ulangi."
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "Memasang uv (pengelola Python)..."
  retry install_uv || true
  command -v uv >/dev/null 2>&1 || fail "uv tidak bisa dipasang. Periksa koneksi internet lalu ulangi."
fi
echo "OK"

step "[2/5] Menyiapkan Python"
# litellm is pinned to a version that needs Python 3.13 or older.
case "$VENV_VERSION" in
  3.13 | 3.12 | 3.11) echo "Sudah ada, dilewati." ;;
  *)
    if [ -e .venv ]; then
      echo "Mengganti .venv lama yang tidak cocok."
      rm -rf .venv
    fi
    if ! retry uv venv --python 3.13 .venv; then
      echo "Mencoba Python yang sudah ada di laptop ini..."
      uv venv --no-python-downloads --python ">=3.11,<3.14" .venv ||
        fail "Python tidak bisa disiapkan. Periksa koneksi internet lalu ulangi."
    fi
    ;;
esac

step "[3/5] Memasang paket (pertama kali sekitar 100 MB, bisa beberapa menit)"
# --python keeps packages out of any conda or other environment that is active.
retry uv pip install --python "$VENV_PYTHON" -r requirements.txt ||
  fail "Paket gagal dipasang. Periksa koneksi internet lalu ulangi; yang sudah terunduh tidak diulang."

step "[4/5] Mengetes project"
"$VENV_PYTHON" run.py --check || fail "Tes gagal. Tunjukkan pesan di atas ke mentor."

step "[5/5] Mengisi agent/.env"
"$VENV_PYTHON" scripts/setup_env.py || fail "agent/.env belum bisa disiapkan. Tunjukkan pesan di atas ke mentor."
