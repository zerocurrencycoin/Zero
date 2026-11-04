#!/usr/bin/env bash
# Unit costs of this host, to compare test hosts: CPU and memory, node start
# (parameter load), proof create and verify times from zcbenchmark on an isolated
# regtest node; optionally Boost and GTest each alone, one RPC script with its node
# logs kept, and the proving-parameter download and hash times. --help for options.
set -euo pipefail
# shellcheck disable=SC2034
ME="host-bench"
# shellcheck disable=SC1091
. "$(dirname "${BASH_SOURCE[0]}")/../zcutil/fzero.sh"
cd "$REPO_ROOT"

usage() {
  cat <<'USAGE'
Usage: contrib/host-bench.sh [-n SAMPLES] [--cpp] [--script NAME] [--params]

  -n SAMPLES     samples per zcbenchmark type (default 3)
  --cpp          also time Boost, then GTest with the gate filter, each alone
  --script NAME  also run qa/rpc-tests/NAME.py with --nocleanup --tracerpc
  --params       also download the proving parameters into a scratch HOME and
                 time the download and the SHA-256 of each file (741 MiB)
  -h | --help    this text

Results: .build/test-logs/<stamp>-host-bench.txt. Node data stays in the printed
/tmp/zbench.* directory. The node uses ports 23961 and 23971, outside the
mainnet, ops-validate, and RPC test ranges. createjoinsplit peaks near 3 GiB.
USAGE
}

N=3
CPP=0
SCRIPT=
PARAMS=0
while [ $# -gt 0 ]; do
  case "$1" in
    -n) N=$2; shift 2 ;;
    --cpp) CPP=1; shift ;;
    --script) SCRIPT=$2; shift 2 ;;
    --params) PARAMS=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; err "unknown option: $1" ;;
  esac
done

OS=$(uname -s)
STAMP=$(date +%Y%m%d_%H%M%S)
mkdir -p "$ZERO_BUILD_DIR/test-logs"
OUT="$ZERO_BUILD_DIR/test-logs/$STAMP-host-bench.txt"
DD=$(mktemp -d /tmp/zbench.XXXXXX)
P2P=23961
RPC=23971
CLI=("$REPO_ROOT/src/zero-cli" -regtest "-datadir=$DD" "-rpcport=$RPC")
if [ "$OS" = Darwin ]; then
  TIMEV=(/usr/bin/time -l)
else
  TIMEV=(/usr/bin/time -v)
fi

log() { echo "$*" | tee -a "$OUT"; }
time_lines() { grep -E 'Elapsed|real|Maximum resident|maximum resident' "$1" | tee -a "$OUT"; }

{
  echo "== host $STAMP"
  uname -srm
  git describe --tags --always --dirty
  if [ "$OS" = Darwin ]; then
    sysctl -n machdep.cpu.brand_string hw.ncpu hw.memsize
  else
    lscpu | grep -E '^Model name|^CPU\(s\)|^Thread|^Core|MHz'
    grep MemTotal /proc/meminfo
  fi
} | tee "$OUT"

VMPID=
NODE_UP=0
# zerod can take long to stop or ignore stop: RPC stop, then TERM after 60 s, KILL after 20 s more.
wait_exit() {
  local pid=$1 tries=$2
  for _ in $(seq 1 "$tries"); do
    kill -0 "$pid" 2>/dev/null || return 0
    sleep 0.5
  done
  return 1
}
stop_node() {
  local pid=
  [ -f "$DD/regtest/zerod.pid" ] && pid=$(cat "$DD/regtest/zerod.pid")
  "${CLI[@]}" stop >/dev/null 2>&1 || true
  if [ -n "$pid" ] && ! wait_exit "$pid" 120; then
    warn "zerod $pid still running 60 s after stop; sending TERM"
    kill "$pid" 2>/dev/null || true
    if ! wait_exit "$pid" 40; then
      warn "zerod $pid still running after TERM; sending KILL"
      kill -9 "$pid" 2>/dev/null || true
    fi
  fi
  NODE_UP=0
}
cleanup() {
  if [ "$NODE_UP" = 1 ]; then
    stop_node
  fi
  if [ -n "$VMPID" ]; then
    kill "$VMPID" 2>/dev/null || true
    VMPID=
  fi
}
trap cleanup EXIT

if [ "$OS" = Linux ] && command -v vmstat >/dev/null; then
  vmstat 5 >"$DD/vmstat.txt" &
  VMPID=$!
fi

touch "$DD/zero.conf"
src/zerod -regtest "-datadir=$DD" "-port=$P2P" "-rpcport=$RPC" -listen=0 -daemon >"$DD/zerod.out" 2>&1
NODE_UP=1
# zero-cli -rpcwait retries connections, not a missing cookie; zerod writes it after start.
for _ in $(seq 1 120); do
  [ -f "$DD/regtest/.cookie" ] && break
  sleep 1
done
"${CLI[@]}" -rpcwait getblockcount >/dev/null
log "== node start"
grep 'Loaded Sapling parameters' "$DD/regtest/debug.log" | tee -a "$OUT"

# verifyjoinsplit takes a serialized JoinSplit, built here by one more Sprout proof.
JS=$("${CLI[@]}" zcsamplejoinsplit)
for t in createjoinsplit verifyjoinsplit createsaplingspend verifysaplingspend \
  createsaplingoutput verifysaplingoutput; do
  log "== zcbenchmark $t $N, seconds per sample"
  if [ "$t" = verifyjoinsplit ]; then
    # zero-cli parses the third zcbenchmark argument as JSON (createjoinsplit threads).
    "${CLI[@]}" zcbenchmark "$t" "$N" "\"$JS\"" | tr -d ' \n' | tee -a "$OUT"
  else
    "${CLI[@]}" zcbenchmark "$t" "$N" | tr -d ' \n' | tee -a "$OUT"
  fi
  echo | tee -a "$OUT"
done
if [ "$OS" = Linux ]; then
  log "== zerod peak RSS"
  grep VmHWM "/proc/$(cat "$DD/regtest/zerod.pid")/status" | tee -a "$OUT"
fi
stop_node

if [ "$CPP" = 1 ]; then
  log "== Boost alone"
  "${TIMEV[@]}" src/test/test_bitcoin --log_level=test_suite >"$DD/boost.log" 2>"$DD/boost.time" \
    || log "Boost failed: $DD/boost.log"
  time_lines "$DD/boost.time"
  log "== GTest alone, gate filter"
  # shellcheck disable=SC1091
  . qa/zcash/test_filters.sh
  "${TIMEV[@]}" src/zero-gtest --gtest_filter="$GTEST_PASS_EXCLUDE" >"$DD/gtest.log" 2>"$DD/gtest.time" \
    || log "GTest failed: $DD/gtest.log"
  time_lines "$DD/gtest.time"
fi

if [ -n "$SCRIPT" ]; then
  log "== RPC script $SCRIPT, node logs in $DD/$SCRIPT"
  (cd qa/rpc-tests && "${TIMEV[@]}" "$(find_python3)" "$SCRIPT.py" --srcdir=../../src \
    --nocleanup --tracerpc "--tmpdir=$DD/$SCRIPT" >"$DD/$SCRIPT.log" 2>"$DD/$SCRIPT.time") \
    || log "$SCRIPT failed: $DD/$SCRIPT.log"
  time_lines "$DD/$SCRIPT.time"
fi

if [ "$PARAMS" = 1 ]; then
  log "== parameter download into a scratch HOME"
  "${TIMEV[@]}" env HOME="$DD/home" ./zcutil/fetch-params.sh >"$DD/fetch.log" 2>"$DD/fetch.time" \
    || log "fetch-params failed: $DD/fetch.log"
  time_lines "$DD/fetch.time"
  PDIR=$(HOME="$DD/home" zero_params_dir)
  log "== SHA-256 per file, seconds"
  for f in sapling-spend.params sapling-output.params sprout-groth16.params; do
    if command -v sha256sum >/dev/null; then
      /usr/bin/time -p sha256sum "$PDIR/$f" >/dev/null 2>"$DD/hash.time"
    else
      /usr/bin/time -p shasum -a 256 "$PDIR/$f" >/dev/null 2>"$DD/hash.time"
    fi
    echo "$f $(awk '/^real/ { print $2 }' "$DD/hash.time")" | tee -a "$OUT"
  done
fi

cleanup
if [ -f "$DD/vmstat.txt" ]; then
  log "== vmstat maximum: swap in, swap out, steal"
  awk 'NR>2 { if ($7>si) si=$7; if ($8>so) so=$8; if ($17>st) st=$17 }
    END { print "si=" si+0, "so=" so+0, "st=" st+0 }' "$DD/vmstat.txt" | tee -a "$OUT"
fi
log "== results $OUT, data $DD"
