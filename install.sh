#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="${PREFIX:-$HOME/.local/bin}"
CONFIG_DIR="${GEMINI_AGENT_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/gagent}"

if [ ! -x "${ROOT_DIR}/bin/gagent" ]; then
  "${ROOT_DIR}/build.sh"
fi

mkdir -p "${INSTALL_DIR}" "${CONFIG_DIR}"
chmod 700 "${CONFIG_DIR}" 2>/dev/null || true

install -m 0755 "${ROOT_DIR}/bin/gagent" "${INSTALL_DIR}/gagent"
ln -sf "${INSTALL_DIR}/gagent" "${INSTALL_DIR}/gemini-agent"

echo "Installed single-file executable:"
echo "  ${INSTALL_DIR}/gagent"
echo "  ${INSTALL_DIR}/gemini-agent -> gagent"
echo "Config directory (0700):"
echo "  ${CONFIG_DIR}"
