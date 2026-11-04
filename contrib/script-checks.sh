#!/usr/bin/env bash
# Run the Zero build, test, and ops scripts once each on this host after a script or setting
# change, and record each step's exit, expected exit, and wall time for comparison across
# hosts. Needs a prior ./zcutil/build.sh. --help for options.
set -euo pipefail
# shellcheck disable=SC2034
ME="script-checks"
# shellcheck disable=SC1091
. "$(dirname "${BASH_SOURCE[0]}")/../zcutil/fzero.sh"
cd "$REPO_ROOT"

usage() {
  cat <<'USAGE'
Usage: contrib/script-checks.sh [--large] [--params] [--no-gate]

Steps: host detection, the bash version check, --help of each Zero script, an incremental build,
check-setup and check-release receipts, prune_logs, fetch-params, checksums, zero-conf,
ops-validate short, the merge gate, the --single --large C++ run, host-bench, and the
host-bench stop sequence.

  --large      also run Tier L alone (rpc-tests.sh -L; 3 to 4 GiB, minutes per script)
  --params     also time a 741 MiB parameter download (host-bench.sh --params)
  --no-gate    skip the merge gate and the --single --large C++ run
  -h | --help  this text

Results: .build/test-logs/<stamp>-script-checks.csv (step, exit, expected, wall s, result),
<stamp>-script-checks-host.txt, and one <stamp>-script-checks-<step>.log per step.
USAGE
}

LARGE=0
PARAMS=0
GATE=1
while [ $# -gt 0 ]; do
  case "$1" in
    --large) LARGE=1; shift ;;
    --params) PARAMS=1; shift ;;
    --no-gate) GATE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; err "unknown option: $1" ;;
  esac
done

STAMP=$(date +%Y%m%d_%H%M%S)
LOGS="$ZERO_BUILD_DIR/test-logs"
mkdir -p "$LOGS"
PREFIX="$LOGS/$STAMP-script-checks"
CSV="$PREFIX.csv"
echo "step,exit,expected,wall_s,result" >"$CSV"
FAILS=0

# step NAME EXPECTED CMD...: run CMD with output to its log; EXPECTED is an exit code or "any".
step() {
  local name=$1 expected=$2 rc=0 t0=$SECONDS result
  shift 2
  "$@" >"$PREFIX-$name.log" 2>&1 || rc=$?
  if [ "$expected" = any ] || [ "$rc" = "$expected" ]; then
    result=pass
  else
    result=FAIL
    FAILS=$((FAILS + 1))
  fi
  echo "$name,$rc,$expected,$((SECONDS - t0)),$result" | tee -a "$CSV"
}

{
  echo "stamp $STAMP"
  uname -srm
  git describe --tags --always --dirty
  echo "bash $BASH_VERSION ($BASH)"
  echo "cores $(host_cores) memory_mib $(host_mem_mib) jobs $(detect_jobs)"
  makeargs_from_argv
  echo "makeargs default ${MAKEARGS[*]}"
  makeargs_from_argv -j3
  echo "makeargs -j3 ${MAKEARGS[*]}"
} | tee "$PREFIX-host.txt"

# bash 3, such as macOS /bin/bash 3.2, must stop at the check in fmessage.sh.
if [ -x /bin/bash ] && [ "$(/bin/bash -c 'echo "${BASH_VERSINFO[0]}"')" -lt 4 ]; then
  step bash-old-stops 1 /bin/bash zcutil/checksums.sh --help
fi

for s in zcutil/build.sh zcutil/check-setup.sh zcutil/check-release.sh zcutil/checksums.sh \
  zcutil/release-linux.sh zcutil/release-macos.sh zcutil/release-win.sh contrib/run-tests.sh \
  contrib/ops-validate.sh contrib/zero-conf.sh contrib/host-bench.sh \
  contrib/boost-suites.sh; do
  step "help-$(basename "$s" .sh)" 0 "./$s" --help
done

step build 0 ./zcutil/build.sh
step build-log-name 0 bash -c 'ls -t .build/????????_??????-build-native.log | head -1'
step check-setup 0 ./zcutil/check-setup.sh --levels=toolchain
step check-release any ./zcutil/check-release.sh --levels=tree
step receipt-names 0 bash -c 'ls -t .build/????????_??????-ready.txt .build/????????_??????-setup.txt | head -2'

# prune_logs keeps the newest N stamped logs of the script and leaves other names alone.
PRUNE_DIR=$(mktemp -d /tmp/zprune.XXXXXX)
# shellcheck disable=SC2016  # the inner bash expands its own variables
step prune-logs 0 bash -c '
  . zcutil/fzero.sh
  ME=build-native
  for s in 20000101_000001 20000101_000002 20000101_000003; do
    touch "$1/$s-build-native.log"; sleep 1
  done
  touch "$1/20000101_000004-native.log" "$1/build-native-20000101-000005.log"
  LOG_FILE="$1/x.log" prune_logs 2
  n=$(ls "$1" | wc -l | tr -d " ")
  ls "$1"
  [ "$n" -eq 4 ] && [ ! -e "$1/20000101_000001-build-native.log" ]
' _ "$PRUNE_DIR"

step fetch-params 0 ./zcutil/fetch-params.sh
SUM_DIR=$(mktemp -d /tmp/zsum.XXXXXX)
echo a >"$SUM_DIR/a.txt"
echo b >"$SUM_DIR/b.txt"
step checksums 0 ./zcutil/checksums.sh "$SUM_DIR"
step checksums-verify 0 ./zcutil/checksums.sh --verify "$SUM_DIR"
echo c >"$SUM_DIR/c.txt"
# shellcheck disable=SC2016  # the inner bash expands its own variables
step checksums-append 0 bash -c '
  zcutil/checksums.sh -o - "$1/c.txt" >>"$1/SHA256SUMS"
  [ "$(wc -l <"$1/SHA256SUMS")" -eq 3 ] && zcutil/checksums.sh --verify "$1"
' _ "$SUM_DIR"
step zero-conf 0 ./contrib/zero-conf.sh lab -dir "$(mktemp -d /tmp/zconf.XXXXXX)"
step ops-validate-short 0 ./contrib/ops-validate.sh short

if [ "$GATE" = 1 ]; then
  step gate 0 ./contrib/run-tests.sh --strict
  step cpp-single-large 0 ./contrib/run-tests.sh --single --small --large --no-python --strict
fi
if [ "$LARGE" = 1 ]; then
  step tier-l 0 ./qa/pull-tester/rpc-tests.sh -L
fi

step host-bench 0 ./contrib/host-bench.sh -n 1 --cpp --script rpc_workqueue_full
if [ "$PARAMS" = 1 ]; then
  step host-bench-params 0 ./contrib/host-bench.sh -n 1 --params
fi

# The stop sequence of host-bench.sh on a process that ignores stop and TERM: TERM after
# 60 s, KILL 20 s later.
# shellcheck disable=SC2016  # the inner bash expands its own variables
step stop-sequence 0 bash -c '
  warn() { echo "WARN: $*" >&2; }
  DD=$(mktemp -d /tmp/zstop.XXXXXX); mkdir -p "$DD/regtest"
  CLI=(false); NODE_UP=1
  bash -c "trap \"\" TERM; while :; do sleep 1; done" &
  echo $! >"$DD/regtest/zerod.pid"
  eval "$(sed -n "/^wait_exit() {/,/^}/p;/^stop_node() {/,/^}/p" contrib/host-bench.sh)"
  stop_node
  ! kill -0 "$(cat "$DD/regtest/zerod.pid")" 2>/dev/null
'

echo "results $CSV; $FAILS unexpected"
[ "$FAILS" = 0 ]
