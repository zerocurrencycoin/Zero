#!/usr/bin/env bash
# Run Zero C++ and RPC test tiers. --help for options.

set -e
if [ -z "${BASH_VERSION:-}" ]; then
    echo "run-tests.sh requires bash (use ./contrib/run-tests.sh or bash contrib/run-tests.sh)" >&2
    exit 2
fi
ME="run-tests"
# shellcheck disable=SC1091
. "$(dirname "${BASH_SOURCE[0]}")/../zcutil/fzero.sh"
cd "$REPO_ROOT"
export BUILDDIR="${BUILDDIR:-$REPO_ROOT}"
export ZERO_RPC_CACHE_DIR="${ZERO_RPC_CACHE_DIR:-$REPO_ROOT/cache}"

LOG_DIR="${LOG_DIR:-$ZERO_BUILD_DIR/test-logs}"
mkdir -p "$LOG_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_PREFIX="$LOG_DIR/${TIMESTAMP}"
# Per-script RPC durations for this run; rpc-tests.sh appends to it.
export RPC_TIMES_CSV="${RPC_TIMES_CSV:-${LOG_PREFIX}-rpc-times.csv}"

. "$REPO_ROOT/qa/zcash/test_filters.sh"

# Tier A basenames for --jobs=N, read from the arrays in qa/pull-tester/rpc-tests.sh.
PYTHON_PASSING=()
while IFS= read -r t; do
    PYTHON_PASSING+=("$t")
done < <("$REPO_ROOT/qa/pull-tester/rpc-tests.sh" -list-csv | awk -F, '$1 == "A" { sub(/\.py$/, "", $3); print $3 }')

echo "Zero test validation - $TIMESTAMP"
echo "Logs: $LOG_DIR"
echo ""

MODE=passing
QUICK=0
NO_PYTHON=0
FULL_SUITE=0
BUILD_CHECKS=0
PYTHON_JOBS=1
STRICT=0
OVERALL_FAIL=0
RPC_SINGLE=""
SINGLE=0
SMALL=0
LARGE=0
declare -A BG_STATUS=()
usage() {
    cat <<'USAGE'
Usage: contrib/run-tests.sh [options] [rpc_test]

Modes (default: pass-only C++ filters + Tier A RPC)
  --fail        only the C++ tests excluded from the gate (qa/zcash/test_filters.sh)
  --all | -all  default C++ filters + rpc-tests.sh -all (Tier A, B pass, Ext pass)
  --rpcfail     rpc-tests.sh -rpcfail (Bfail + Efail diagnostic; no C++, no util)
  --suite       qa/zcash/full_test_suite.py only
  rpc_test      one qa/rpc-tests script by basename; skips C++ and util

Options
  --strict        exit 1 if any step failed (default: exit 0 with WARNING)
  --quick         util, secp256k1, univalue, check-symbols, check-security only
  --no-python     skip Python RPC tests
  --build-checks  run make check-security
  --jobs=N        parallel Tier A RPC (default 1; serial is the supported gate)
  --large         also run Tier L RPC and the GTEST_SPROUT_PROOF tests, each alone
                  after the other steps (3 to 4 GiB peak); overrides --small
  --single        run every step alone, C++ suites one after the other; automatic
                  below 4 cores, where parallel suites share the cores and distort timings
  --small         no 3 GiB steps; automatic below 6 GiB of memory
  -h | --help     this text

Env
  ZERO_MINE_COINBASE=1  mine 1000 blocks for get_coinbase_address tests (slow)
USAGE
}
for arg in "$@"; do
    case "$arg" in
        -h|--help) usage; exit 0 ;;
        --quick) QUICK=1 ;;
        --no-python) NO_PYTHON=1 ;;
        --build-checks) BUILD_CHECKS=1 ;;
        --strict) STRICT=1 ;;
        --fail) MODE=fail ;;
        --all|-all) MODE=all ;;
        --rpcfail) MODE=rpcfail ;;
        --suite) FULL_SUITE=1 ;;
        --jobs=*) PYTHON_JOBS="${arg#--jobs=}" ;;
        --large) LARGE=1 ;;
        --single) SINGLE=1 ;;
        --small) SMALL=1 ;;
        -*)
            echo "Unknown option: $arg" >&2
            usage >&2
            exit 2
            ;;
        *)
            # Single RPC script: proxy_test / proxy_test.py / path/to/proxy_test.py
            base="$(basename "$arg")"
            base="${base%.py}"
            if [ -n "$RPC_SINGLE" ]; then
                echo "Only one rpc_test name allowed (got '$RPC_SINGLE' and '$base')" >&2
                exit 2
            fi
            if [ ! -f "$REPO_ROOT/qa/rpc-tests/${base}.py" ]; then
                echo "Unknown rpc_test: $arg (expected qa/rpc-tests/${base}.py)" >&2
                exit 2
            fi
            RPC_SINGLE="$base"
            ;;
    esac
done

HOST_CORES=$(host_cores)
HOST_MEM_MIB=$(host_mem_mib)
if [ "$SINGLE" -eq 0 ] && [ "$HOST_CORES" -lt 4 ]; then
    SINGLE=1
    echo "NOTE: $HOST_CORES cores: running steps one after the other (as --single)"
fi
# --large asks for the 3 GiB steps explicitly and overrides both --small and the memory gate.
if [ "$LARGE" -eq 1 ]; then
    SMALL=0
    if [ "$HOST_MEM_MIB" -lt 6144 ]; then
        echo "NOTE: --large on ${HOST_MEM_MIB} MiB memory: the 3 GiB steps may swap"
    fi
elif [ "$SMALL" -eq 0 ] && [ "$HOST_MEM_MIB" -lt 6144 ]; then
    SMALL=1
    echo "NOTE: ${HOST_MEM_MIB} MiB memory: no 3 GiB steps (as --small)"
fi
if [ "$SINGLE" -eq 1 ] && [ "$PYTHON_JOBS" -gt 1 ]; then
    echo "NOTE: --single runs RPC scripts serially; ignoring --jobs=$PYTHON_JOBS"
    PYTHON_JOBS=1
fi

if [ "$NO_PYTHON" -eq 0 ]; then
    run_check_setup --levels=toolchain || exit 1
fi


bump_fail() {
    OVERALL_FAIL=1
}

run_cmd() {
    local name="$1"
    shift
    local log="$LOG_PREFIX-$name.log"
    local status
    echo "=== $name ==="
    set +e
    "$@" 2>&1 | tee "$log"
    status=${PIPESTATUS[0]}
    set -e
    if [ "$status" -eq 0 ]; then
        echo "PASS: $name"
        return 0
    else
        echo "FAIL: $name (see $log)"
        return 1
    fi
}

run_bg() {
    local name="$1"
    shift
    local log="$LOG_PREFIX-$name.log"
    if [ "$SINGLE" -eq 1 ]; then
        echo "=== $name ===" >&2
    else
        echo "=== $name (background) ===" >&2
    fi
    "$@" >"$log" 2>&1 &
    BG_LAST_PID=$!
    if [ "$SINGLE" -eq 1 ]; then
        # One step at a time: wait here and keep the status for bg_wait.
        local status=0
        wait "$BG_LAST_PID" 2>/dev/null || status=$?
        BG_STATUS[$BG_LAST_PID]=$status
    fi
}

bg_wait() {
    if [ -n "${BG_STATUS[$1]:-}" ]; then
        return "${BG_STATUS[$1]}"
    fi
    wait "$1" 2>/dev/null
}

if [ "$BUILD_CHECKS" -eq 1 ]; then
    echo "--- Build checks ---"
    PY3="$(find_python3 || true)"
    if [ -n "$PY3" ]; then
        if [[ "$PY3" == /* ]]; then
            PY_DIR="$(dirname "$PY3")"
        else
            PY_DIR="$(dirname "$(command -v "$PY3")")"
        fi
        run_cmd "check-security" env PATH="$PY_DIR:$PATH" make -C src check-security || true
    else
        echo "Skipping check-security: no python in PATH (set PYTHON or use python3)"
    fi
    echo ""
fi

if [ "$FULL_SUITE" -eq 1 ]; then
    PY3="$(find_python3 || true)"
    if [ -z "$PY3" ]; then
        echo "FAIL: Python 3.10+ required for full_test_suite"
        exit 1
    fi
    FULL_SUITE_SKIP=()
    if [ "$(uname -s)" = "Darwin" ]; then
        FULL_SUITE_SKIP=(--skip sec-hard --skip no-dot-so)
    fi
    echo "--- full_test_suite (--suite) ---"
    if ! run_cmd "full_test_suite" "$PY3" "$REPO_ROOT/qa/zcash/full_test_suite.py" "${FULL_SUITE_SKIP[@]}"; then
        echo "FAIL: full_test_suite exited with error"
        exit 1
    fi
    echo "--- Done. Logs in $LOG_DIR ---"
    exit 0
fi

# Single RPC script by name: only that test (no util / C++ / Tier A).
if [ -n "$RPC_SINGLE" ]; then
    echo "--- Single RPC: qa/rpc-tests/${RPC_SINGLE}.py ---"
    PY3="$(find_python3 || true)"
    if [ -z "$PY3" ]; then
        echo "FAIL: Python 3.10+ required for RPC tests"
        exit 1
    fi
    export PYTHON="$PY3"
    if [ "$(uname -s)" = "Darwin" ]; then
        orphaned=$(pgrep -f "zerod -datadir=/var/folders" 2>/dev/null | wc -l)
        if [ "$orphaned" -gt 0 ]; then
            echo "--- Killing $orphaned orphaned zerod ---"
            pkill -f "zerod -datadir=/var/folders" 2>/dev/null || true
        fi
    fi
    if ! run_cmd "rpc-$RPC_SINGLE" \
        env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" "$RPC_SINGLE"; then
        bump_fail
    fi
    echo ""
    echo "--- Done. Logs in $LOG_DIR ---"
    if [ "$OVERALL_FAIL" -eq 1 ]; then
        if [ "$STRICT" -eq 1 ]; then
            echo "FAIL: $RPC_SINGLE failed with --strict" >&2
            exit 1
        fi
        echo "WARNING: $RPC_SINGLE failed. Re-run with --strict to exit 1 on failure."
        exit 0
    fi
    exit 0
fi

# --rpcfail: RPC known-fail tiers only (-Bfail -Efail).
if [ "$MODE" = "rpcfail" ]; then
    echo "--- --rpcfail: RPC -Bfail -Efail (diagnostic; no util, no C++) ---"
    PY3="$(find_python3 || true)"
    if [ -n "$PY3" ]; then
        export PYTHON="$PY3"
        if ! run_cmd "rpc-rpcfail" \
            env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" -rpcfail; then
            bump_fail
        fi
    else
        echo "Skipping Python RPC tests: Python 3.10+ not found"
    fi
    echo ""
    echo "--- Done. Logs in $LOG_DIR ---"
    if [ "$OVERALL_FAIL" -eq 1 ]; then
        if [ "$STRICT" -eq 1 ]; then
            echo "FAIL: one or more steps failed with --strict" >&2
            exit 1
        fi
        echo "WARNING: one or more steps failed. Re-run with --strict to exit 1 on failure."
    fi
    exit 0
fi

# --fail: only the known-failing suites (hang / crash / fail).
if [ "$MODE" = "fail" ]; then
    echo "--- --fail: known hang / crash / fail C++ suites only (no util, no RPC) ---"
    if [ "$QUICK" -eq 1 ]; then
        echo "NOTE: --quick with --fail skips C++; run without --quick to execute excluded suites."
    else
        GTEST_PID=""
        if [ -x "src/zero-gtest" ]; then
            echo "--- GTest: CachedWitnessesCleanIndex (needs pcoinsTip/disk-block harness) ---"
            run_bg "zero-gtest-fail-only" \
                ./src/zero-gtest --gtest_filter="$GTEST_FAIL_ONLY"
            GTEST_PID=$BG_LAST_PID
        fi
        BTEST_PID=""
        if [ -x "src/test/test_bitcoin" ] && [ -n "$BOOST_FAIL_ONLY" ]; then
            echo "--- Boost fail-only: $BOOST_FAIL_ONLY ---"
            run_bg "test_bitcoin-fail-only" \
                ./src/test/test_bitcoin --run_test="$BOOST_FAIL_ONLY" --log_level=test_suite
            BTEST_PID=$BG_LAST_PID
        fi
        if [ -n "$GTEST_PID" ] && ! bg_wait "$GTEST_PID"; then
            echo "FAIL: zero-gtest (see $LOG_PREFIX-zero-gtest-fail-only.log)"
            bump_fail
        fi
        if [ -n "$BTEST_PID" ] && ! bg_wait "$BTEST_PID"; then
            echo "FAIL: test_bitcoin (see $LOG_PREFIX-test_bitcoin-fail-only.log)"
            bump_fail
        fi
        if [ -z "$GTEST_PID" ] && [ -z "$BTEST_PID" ]; then
            echo "FAIL: --fail requires src/zero-gtest and/or src/test/test_bitcoin"
            bump_fail
        fi
    fi
    echo ""
    echo "--- Done. Logs in $LOG_DIR ---"
    if [ "$OVERALL_FAIL" -eq 1 ]; then
        if [ "$STRICT" -eq 1 ]; then
            echo "FAIL: one or more steps failed with --strict" >&2
            exit 1
        fi
        echo "WARNING: one or more steps failed. Re-run with --strict to exit 1 on failure."
    fi
    exit 0
fi

echo "--- Quick tests ---"
if ! run_cmd "bitcoin-util-test" \
    bash -c "cd \"$REPO_ROOT/src\" && srcdir=\$(pwd) PYTHONPATH=\$(pwd)/test python3 test/bitcoin-util-test.py"; then
    bump_fail
fi

if ! run_cmd "secp256k1-check" make -C src secp256k1-check; then
    bump_fail
fi
if ! run_cmd "univalue-check" make -C src univalue-check; then
    bump_fail
fi

if [ -x "src/zerod" ]; then
    if ! run_cmd "check-symbols" make -C src check-symbols 2>/dev/null; then
        bump_fail
    fi
    if ! run_cmd "check-security" make -C src check-security 2>/dev/null; then
        bump_fail
    fi
fi

if [ "$QUICK" -eq 0 ]; then
    echo ""
    GTEST_PID=""
    if [ -x "src/zero-gtest" ]; then
        echo "--- GTest (excludes --fail suites: CachedWitnessesCleanIndex) ---"
        run_bg "zero-gtest" \
            ./src/zero-gtest --gtest_filter="$GTEST_PASS_EXCLUDE"
        GTEST_PID=$BG_LAST_PID
    fi

    echo ""
    BTEST_PID=""
    if [ -x "src/test/test_bitcoin" ]; then
        echo "--- Boost ---"
        if [ -n "$BOOST_PASS_EXCLUDE" ]; then
            run_bg "test_bitcoin" \
                ./src/test/test_bitcoin --run_test="$BOOST_PASS_EXCLUDE" --log_level=test_suite
        else
            run_bg "test_bitcoin" \
                ./src/test/test_bitcoin --log_level=test_suite
        fi
        BTEST_PID=$BG_LAST_PID
    fi

    echo "zero-gtest PID: $GTEST_PID"
    echo "test_bitcoin PID: $BTEST_PID"
    echo "Waiting for background tests..."
    if [ -n "$GTEST_PID" ] && ! bg_wait "$GTEST_PID"; then
        echo "FAIL: zero-gtest (see $LOG_PREFIX-zero-gtest.log)"
        bump_fail
    fi
    if [ -n "$BTEST_PID" ] && ! bg_wait "$BTEST_PID"; then
        echo "FAIL: test_bitcoin (see $LOG_PREFIX-test_bitcoin.log)"
        bump_fail
    fi
    if [ "$LARGE" -eq 1 ] && [ -x "src/zero-gtest" ]; then
        echo "--- GTest Sprout proofs alone (--large) ---"
        if ! run_cmd "zero-gtest-sprout-proof" ./src/zero-gtest --gtest_filter="$GTEST_SPROUT_PROOF"; then
            bump_fail
        fi
    fi
fi

if [ "$NO_PYTHON" -eq 0 ]; then
    echo ""
    if [ "$(uname -s)" = "Darwin" ]; then
        orphaned=$(pgrep -f "zerod -datadir=/var/folders" 2>/dev/null | wc -l)
        if [ "$orphaned" -gt 0 ]; then
            echo "--- Killing $orphaned orphaned zerod ---"
            pkill -f "zerod -datadir=/var/folders" 2>/dev/null || true
        fi
    fi
    PY3="$(find_python3 || true)"
    if [ -n "$PY3" ]; then
        export PYTHON="$PY3"
        if [ "$MODE" = "all" ]; then
            echo "--- Python RPC (rpc-tests.sh -all: -A -B -E pass) ---"
            if ! run_cmd "rpc-all" \
                env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" -all; then
                bump_fail
            fi
        elif [ "$PYTHON_JOBS" -gt 1 ]; then
            echo "--- Python RPC (pass-only: ${#PYTHON_PASSING[@]} tests, jobs=$PYTHON_JOBS) ---"
            PIDS=()
            PYNAMES=()
            for t in "${PYTHON_PASSING[@]}"; do
                run_bg "rpc-$t" \
                    env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" "$t"
                PIDS+=("$BG_LAST_PID")
                PYNAMES+=("$t")
                while [ "$(jobs -r 2>/dev/null | wc -l)" -ge "$PYTHON_JOBS" ]; do sleep 1; done
            done
            pi=0
            for p in "${PIDS[@]}"; do
                name="${PYNAMES[$pi]}"
                pi=$((pi + 1))
                if ! wait "$p" 2>/dev/null; then
                    echo "FAIL: parallel RPC rpc-$name (PID $p, log $LOG_PREFIX-rpc-$name.log)"
                    bump_fail
                fi
            done
        else
            echo "--- Python RPC (Tier A: rpc-tests.sh -A) ---"
            if ! run_cmd "rpc-tier-a" \
                env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" -A; then
                bump_fail
            fi
        fi
        if [ "$LARGE" -eq 1 ]; then
            echo "--- Python RPC Tier L alone (--large: rpc-tests.sh -L) ---"
            if ! run_cmd "rpc-tier-l" \
                env PYTHON="$PY3" "$REPO_ROOT/qa/pull-tester/rpc-tests.sh" -L; then
                bump_fail
            fi
        fi
    else
        echo "Skipping Python RPC tests: Python 3.10+ not found"
    fi
fi

echo ""
echo "--- Done. Logs in $LOG_DIR ---"
echo "Review: ls -la $LOG_PREFIX-*.log"
if [ "$OVERALL_FAIL" -eq 1 ]; then
    if [ "$STRICT" -eq 1 ]; then
        echo "FAIL: one or more steps failed with --strict" >&2
        exit 1
    fi
    echo "WARNING: one or more steps failed. Re-run with --strict to exit 1 on failure."
    exit 0
fi
exit 0
