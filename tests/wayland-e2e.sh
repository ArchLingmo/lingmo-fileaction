#!/bin/bash
# The drag gesture on Wayland, in the nested and isolated KWin of scripts/wayland-nested-test.sh
# (the real session is never touched).
# usage: tests/wayland-e2e.sh OUTDIR
#   BUILD   lingmo-fileaction build dir (default ./build)
#   E2E_SCALE=1.25 E2E_OUTPUTS=2 (wheel on the second)  E2E_SOURCE_QPA=xcb (drag from an XWayland app)
#   E2E_NO_PLUGIN=1 (with PLUGIN unset and nothing installed: what is left without it)
#   PLUGIN  lingmo_draggesture.so (default: the installed one)
set -e
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
OUT=$(mkdir -p "${1:?OUTDIR}" && cd "$1" && pwd)
BUILD=$(cd "${BUILD:-$HERE/../build}" && pwd)
PY=/usr/bin/python3.14; [ -x "$PY" ] || PY=$(readlink -f /usr/bin/python3)
rm -f "$OUT/results.txt"
extra=()
if [ -n "${PLUGIN:-}" ]; then
    mkdir -p "$OUT/qtplugins/kwin/plugins"
    cp "$PLUGIN" "$OUT/qtplugins/kwin/plugins/"
    extra=(--kwin-env "QT_PLUGIN_PATH=$OUT/qtplugins")
fi
"$HERE/../../scripts/wayland-nested-test.sh" --size 1600x900 --log "$OUT/nested" --timeout 170 --scale "${E2E_SCALE:-1}" --outputs "${E2E_OUTPUTS:-1}" "${extra[@]}" \
    --run "env E2E_SCALE=${E2E_SCALE:-1} E2E_OUTPUTS=${E2E_OUTPUTS:-1} E2E_SOURCE_QPA=${E2E_SOURCE_QPA:-wayland} E2E_NO_PLUGIN=${E2E_NO_PLUGIN:-} $PY $HERE/wayland_e2e.py $OUT $BUILD; touch $OUT/done" --shot-after "${SECONDS_TO_RUN:-60}" --shot end --windows
! grep -q ^FAIL "$OUT/results.txt"
