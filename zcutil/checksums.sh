#!/usr/bin/env bash
# Copyright 2026 Zero Developers
# Write or verify SHA256SUMS for release artifacts. --help for options.
set -euo pipefail
# shellcheck disable=SC2034
ME="checksums"
# shellcheck disable=SC1091
. "$(dirname "${BASH_SOURCE[0]}")/fzero.sh"
# A DIR argument is relative to where the script is run; the default is the repository's artifacts/.
CALLER_DIR=$PWD
cd "$REPO_ROOT"

usage() {
  cat <<'USAGE'
Usage: zcutil/checksums.sh [-o OUT] FILE...
       zcutil/checksums.sh [-o OUT] [DIR]
       zcutil/checksums.sh --verify [SUMS]

Write SHA256SUMS lines, one per file with its bare file name, or check files against them.

  FILE...      hash these files; OUT defaults to SHA256SUMS in the current directory
  DIR          hash every file in DIR except sums and signatures; OUT defaults to
               DIR/SHA256SUMS (DIR defaults to the repository's artifacts/)
  -o OUT       write to OUT, replacing it; - writes to stdout, so a script can append
               with: checksums.sh -o - FILE... >> SHA256SUMS
  --verify     check the files listed in SUMS (a file, or a DIR holding SHA256SUMS;
               default artifacts/) that are present beside it; exit 1 on any mismatch
  -h | --help  this text

Verification looks the names up beside SUMS, so keep the files there to check them:
`sha256sum --ignore-missing -c SHA256SUMS` on Linux, `shasum -a 256 --ignore-missing -c
SHA256SUMS` on macOS. Run after platform signing (codesign, Authenticode).
USAGE
}

VERIFY=0
OUT=
ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --verify) VERIFY=1; shift ;;
    -o) OUT=$2; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    -*) usage >&2; exit 2 ;;
    /*) ARGS+=("$1"); shift ;;
    *) ARGS+=("$CALLER_DIR/$1"); shift ;;
  esac
done

if [ "$VERIFY" -eq 1 ]; then
  SUMS=${ARGS[0]:-$REPO_ROOT/artifacts}
  [ -d "$SUMS" ] && SUMS="$SUMS/SHA256SUMS"
  [ -f "$SUMS" ] || err "no sums file: $SUMS"
  cd "$(dirname "$SUMS")"
  sha256_cmd --ignore-missing -c "$(basename "$SUMS")" || err "checksum mismatch in $SUMS"
  step_done "Verify $(basename "$SUMS")"
  exit 0
fi

FILES=()
if [ "${#ARGS[@]}" -eq 0 ] || { [ "${#ARGS[@]}" -eq 1 ] && [ -d "${ARGS[0]}" ]; }; then
  DIR=${ARGS[0]:-$REPO_ROOT/artifacts}
  [ -n "$OUT" ] || OUT="$DIR/SHA256SUMS"
  while IFS= read -r f; do FILES+=("$DIR/$f"); done < <(
    cd "$DIR" && find . -maxdepth 1 -type f ! -name 'SHA256SUMS*' ! -name '.*' | sed 's|^\./||' \
      | LC_ALL=C sort
  )
else
  [ -n "$OUT" ] || OUT="$CALLER_DIR/SHA256SUMS"
  FILES=("${ARGS[@]}")
fi
[ "${#FILES[@]}" -gt 0 ] || err "no files to hash"
[ "$OUT" = - ] || case "$OUT" in /*) ;; *) OUT="$CALLER_DIR/$OUT" ;; esac

# One line per file, "<hash>  <bare name>", hashed from the file's own directory.
lines() {
  local f
  for f in "${FILES[@]}"; do
    [ -f "$f" ] || err "not a file: $f"
    (cd "$(dirname "$f")" && sha256_cmd "$(basename "$f")")
  done
}
if [ "$OUT" = - ]; then
  lines
else
  lines >"$OUT.tmp"
  mv "$OUT.tmp" "$OUT"
  step_done "Write $(basename "$OUT") (${#FILES[@]} files)"
  notice "$OUT"
fi
