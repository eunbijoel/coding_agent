#!/usr/bin/env bash
# Container entrypoint: prepare the Excel Analyzer venv (best effort), then start the app.
#
# Excel Analyzer is mounted from the host at $CODING_AGENT_EXCEL_ROOT. Its host .venv cannot
# run in this image, so its requirements are installed into $EXCEL_VENV (a named volume).
# Setup runs in the background and never blocks or fails the app; if it fails, only the
# Excel tools stay unavailable (the sidebar notice shows why).
set -u

EXCEL_ROOT="${CODING_AGENT_EXCEL_ROOT:-}"
EXCEL_VENV="${EXCEL_VENV:-/opt/excel-venv}"

setup_excel_venv() {
  local req="$EXCEL_ROOT/requirements.txt"
  if [ -z "$EXCEL_ROOT" ] || [ ! -f "$req" ]; then
    echo "[excel-venv] skipped: no requirements.txt under '${EXCEL_ROOT}'"
    return 0
  fi

  local want
  want="$(sha256sum "$req" | cut -d' ' -f1)"
  if [ -x "$EXCEL_VENV/bin/python" ] && [ "$(cat "$EXCEL_VENV/.req-hash" 2>/dev/null)" = "$want" ]; then
    echo "[excel-venv] up to date"
    return 0
  fi

  echo "[excel-venv] installing Excel Analyzer dependencies (first start takes a few minutes)"
  python -m venv "$EXCEL_VENV" || return 1

  # streamlit/pytest are UI/dev only. pandasai pins python<3.12, so install it with --no-deps
  # after its runtime dependencies (listed in the same requirements file).
  local filtered pandasai_spec
  filtered="$(mktemp)"
  grep -v -i -E '^[[:space:]]*(pandasai|streamlit|pytest)([<>=!~[:space:]]|$)' "$req" > "$filtered"
  pandasai_spec="$(grep -i -E '^[[:space:]]*pandasai[<>=!~]' "$req" | head -1)"

  "$EXCEL_VENV/bin/pip" install --no-cache-dir --upgrade pip \
    && "$EXCEL_VENV/bin/pip" install --no-cache-dir -r "$filtered" \
    && { [ -z "$pandasai_spec" ] || "$EXCEL_VENV/bin/pip" install --no-cache-dir --no-deps "$pandasai_spec"; } \
    || { echo "[excel-venv] install FAILED; Excel tools stay unavailable"; rm -f "$filtered"; return 1; }

  rm -f "$filtered"
  echo "$want" > "$EXCEL_VENV/.req-hash"
  echo "[excel-venv] ready"
}

# Send background output to the container log (docker compose logs).
( setup_excel_venv > /proc/1/fd/1 2>&1 & )

exec "$@"
