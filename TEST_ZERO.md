# TEST_ZERO

Needs a build per BUILD_ZERO "Build".

---

## Run

`./contrib/run-tests.sh [mode] [options] [rpc_test]`; the default mode is the merge gate: the C++ gate filters, then Tier A.

| Mode | Runs |
|------|------|
| (none) | Merge gate: utilities, C++ gate filters, Tier A |
| `--all` | Release test run: adds Tiers B and E (`rpc-tests.sh -all`) |
| `--fail` | Only the C++ tests excluded from the gate (`qa/zcash/test_filters.sh`) |
| `--rpcfail` | `rpc-tests.sh -rpcfail`: `Bfail` then `Efail`, diagnostic; no C++ |
| `--suite` | `qa/zcash/full_test_suite.py` with the ELF hardening checks; ELF stages skipped on macOS |
| `rpc_test` | One `qa/rpc-tests` script by name; no C++ |

| Option | Effect |
|--------|--------|
| `--strict` | Exit 1 if a step failed; without it, `WARNING` and exit 0 |
| `--quick` | Utilities, secp256k1, univalue, `check-symbols`, `check-security` only |
| `--no-python` | No RPC scripts |
| `--build-checks` | Also `make check-security` |
| `--jobs=N` | Tier A scripts N at a time; the gates run serially, since more than 1 is reported to hang `paymentdisclosure` |
| `--single` | Every step alone, GTest before Boost; automatic below 4 cores |
| `--small` | No 3 GiB step; automatic below 6 GiB of memory |
| `--large` | Also Tier L and the `GTEST_SPROUT_PROOF` tests, each alone after the rest; overrides `--small` and the memory gate |
| `ZERO_MINE_COINBASE=1` | Environment: mine 1000 blocks for the `get_coinbase_address` tests |

One tier or script without the C++ steps: `./qa/pull-tester/rpc-tests.sh -A` (or `-B`, `-E`, `-L`, `-Bfail`, `-Efail`), or `./qa/pull-tester/rpc-tests.sh <basename>`; one script outside the runner: `qa/rpc-tests/README.md`.

A script that calls `skip_test` exits 0 without running. Logs and `<stamp>-rpc-times.csv`, the seconds per RPC script, are in `.build/test-logs/`. The release run takes about 25 minutes on ARM64 macOS and about 47 on a 2-core 4 GB Linux host (`<stamp>-rpc-times.csv`).

Scripts run with `$PYTHON` or their `python3` shebang. The RPC cache `<repo>/cache/` is rebuilt to height 725 when missing. Each script process takes 8 P2P ports in 24000-26999 and 8 RPC ports in 27000-29999 at offset `8 * pid % 2991` (`p2p_port`, `rpc_port` in `test_framework/util.py`), so scripts whose PIDs differ by less than 373 can run in parallel.

---

## Layers

| Layer | Entry | In the merge gate |
|-------|-------|-------------------|
| Utilities, secp256k1, univalue, symbols | `src/test/bitcoin-util-test.py`, `make check`, `check-symbols`, `check-security` | Yes; `--quick` runs only these |
| GTest | `src/zero-gtest` | Yes, except `WalletTests.CachedWitnessesCleanIndex` and the Sprout-proof tests in `GTEST_SPROUT_PROOF`, which only `--large` runs |
| Boost | `src/test/test_bitcoin` | Yes |
| Python RPC | `qa/pull-tester/rpc-tests.sh` | Tier A |
| Full suite | `qa/zcash/full_test_suite.py` | No; `--suite`, ELF stages skipped on macOS |
| Operational | `contrib/ops-validate.sh` | No; the release bar requires `short` |

The C++ gate filters are in `qa/zcash/test_filters.sh`.

---

## Tiers

| Tier | Flag | Runs in |
|------|------|---------|
| A | `-A` | Merge gate and release test run |
| B | `-B` | Release test run; `txn_doublespend` runs twice |
| E | `-E` | Release test run |
| L | `-L` | `--large` only: `zerod` peak RSS 3 to 4 GiB, 1 to 4 minutes per script |
| Bfail | `-Bfail` | Diagnostic: scripts to port, then Sprout-era scripts |
| Efail | `-Efail` | Diagnostic; `-rpcfail` runs `-Bfail` then `-Efail` |

Tier membership is in the arrays of `qa/pull-tester/rpc-tests.sh`. A held script moves to a pass tier after five clean serial runs. After a tier change, regenerate the inventory in the same change:

```bash
./qa/pull-tester/rpc-tests.sh -list-csv qa/rpc-tests/test_tier_inventory.csv
```

---

## Writing tests for Zero

Regtest coinbase matures after `COINBASE_MATURITY` = 720 blocks, and the cache tip is `CACHE_TIP` = 725; Zcash tests assume 100 and 200. Write heights relative to `CACHE_TIP` or the current tip, and upgrade activations relative to `COINBASE_MATURITY`. Helpers in `qa/rpc-tests/test_framework/util.py`: `mine_until_mature`, `ensure_coinbase_utxos`, and `get_coinbase_address` for spendable coinbase; `block_subsidy`, `miner_share`, and `dev_fee_share` with `REGTEST_HALVING` for amounts, covering the regtest development fee window at heights 1000 to 1500. Heights in raw transactions are 4-byte little-endian.

Boost `equihash_tests` checks the mainnet (192,7) genesis and height-1 headers and the regtest (48,5) vectors in `src/test/data/`. A failing vector means `chainparams.cpp`, `pow.cpp`, or `CheckEquihashSolution` drifted: fix that code, never the parameters or the `ZERO_PoW` personalization, which would fork the node off mainnet. The Python solver `test_framework/equihash.py` solves only (48,5) with the `ZcashPoW` personalization, so its blocks fail on the node.

---

## Held scripts

Blockers from single serial runs on macOS.

| Hold | Scripts | Blocker |
|------|---------|---------|
| Height 200 | `wallet_addresses`, `rescan_import`, `reorg_limit`, `wallet_listnotes`, `wallet_sapling` | Assert `getblockcount() == 200` on the 725-block cache |
| Absolute heights | `wallet_listreceived` | `generate_and_sync` targets absolute heights at or below the cache tip |
| Clean chain below maturity | `wallet_changeaddresses`, `wallet_persistence`, `finalsaplingroot`, `shorter_block_times` | Mine 0 to 200 blocks on a clean chain, then need a coinbase that matures at 720 |
| Python-solved blocks | `bip65-cltv-p2p`, `bipdersig-p2p`, `invalidblockrequest`, `p2p-acceptblock` | Blocks fail `CheckEquihashSolution` and `CheckProofOfWork`: personalization, section "Writing tests for Zero" |
| GBT proposals | `getblocktemplate_proposals` | `template_to_bytes` builds a block rejected as "Block decode failed" |
| Fee estimate | `smartfees` | Pays to Bitcoin P2SH addresses, rejected as "Invalid Zero address" |
| Fork warnings | `hardforkdetection`, `forknotify` | `-blockversion=2` is below the minimum 4; no warning for up-version blocks |
| Obsolete | `pruning` | Needs `-prune`, which Zero lacks; upstream reference |
| Retired Sprout | `prioritisetransaction`, `wallet_treestate`, `wallet_overwintertx`, `mergetoaddress_sprout`, `sprout_sapling_migration`, `turnstile`, `zcjoinsplit`, `zcjoinsplitdoublespend` | Sprout-era or manual testnet; `zcjoinsplit*` need `-DENABLE_ZCRAW_RPC` |
| GTest | `WalletTests.CachedWitnessesCleanIndex` | Needs a reindex-style `pcoinsTip` and blocks on disk; run with `--fail` |

---

## Release bar

On the release commit, on each build host in BUILD_ZERO "Scope"; a run proves only its own OS.

| Check | macOS ARM64 | Linux x86_64 | Windows |
|-------|-------------|--------------|---------|
| `./contrib/run-tests.sh --all`, summary clean | Required | Required, with `python3-zmq` for `zmq_test.py` | One start of `zerod.exe`, by `release-win.sh` under Wine or on Windows; without it the Windows archive leaves the release |
| `--suite` | ELF stages skipped | Optional | -- |
| `./contrib/ops-validate.sh short`; `live` when a node runs on the operator datadir | Required | Required | -- |
| Zerowallet, section "Operational checks" | Manual | Manual if used | Manual if used |

Which OS gates block a release is decided per release.

---

## Operational checks

`contrib/ops-validate.sh` runs `zerod` isolated (`-listen=0 -connect=0 -maxconnections=0`, no peers, no sync) on scratch data: `/tmp/zero-ops-validate` (RPC 23941) and `/tmp/zero-ops-eq` (RPC 23951). It refuses the operator datadir without `--force`, and RPC ports 23801-23820. The node runs with `-disablewallet` unless `--wallet=PATH`, `p0`, `p1`, or `fat` is given; `reindex` and `rescan` copy that wallet in, other commands create an empty one. `live` only reads the operator node over RPC. Each check appends one JSON line (time, check, exit, git head, `zerod` SHA-256, datadirs, height, duration) to `.build/ops-status.jsonl`, or to `ZERO_OPS_LEDGER`.

| Commands | Needs | Use when |
|----------|-------|----------|
| `equihash`, `verifyeq`, `solveeq`, `mine` | Built binaries | PoW, mining, or Equihash changes; `solveeq` for timing only |
| `smoke`, `short`, `cold`, `restart`, `attach`, `stop` | Built binaries | Every release candidate (`short`); startup or shutdown changes |
| `live` | A node on the operator datadir | Release candidate against real data |
| `copy`, `reindex`, `rescan`, `bootstrap` | Stopped source datadir; snapshot archives or a `bootstrap.dat` copy | Reindex, import, rescan, index settings, or wallet sync changes |

**Unit costs.** `./contrib/host-bench.sh` times a host for comparison: CPU and memory, the parameter load at node start, and `zcbenchmark` proof creation and verification on an isolated regtest node (ports 23961 and 23971); results go to `.build/test-logs/<stamp>-host-bench.txt`.

| Option | Effect |
|--------|--------|
| `-n SAMPLES` | Samples per `zcbenchmark` type (default 3) |
| `--cpp` | Also times Boost, then GTest with the gate filter, each alone |
| `--script NAME` | Also runs `qa/rpc-tests/NAME.py` with `--nocleanup --tracerpc` and keeps its node logs |
| `--params` | Also downloads the proving parameters into a scratch `HOME` and times the download and each file's SHA-256 |

**Boost suites one by one.** `./contrib/boost-suites.sh [--exclude=SUITE,...]` runs each `test_bitcoin` suite as its own process and writes `<stamp>-boost-suites.log` and `.txt` with pass or fail per suite; `Checkpoints_tests` is excluded by default.

`mine` generates on regtest (48,5), never on mainnet. `verifyeq` and `solveeq` time (192,7) with `zcbenchmark`, which cannot select the tromp solver; tromp runs only in the mainnet miner (README "Optional CPU mining").

**Zerowallet.** Without sending:

| Step | Node | Checks |
|------|------|--------|
| Connection | `ops-validate.sh cold zerowallet keep --wallet=PATH`, `attach`, then `stop` | Connection with the credentials in `/tmp/zero-ops-validate/zero.conf`, new addresses, error dialogs |
| History and sync | A synced datadir copy from `contrib/zero-conf.sh zerowallet` with non-default `port` and `rpcport`, and a disposable wallet copy | History, and the spinner reaching the peers' tip; an idle spinner does not prove sync |

**Explorer.** Template `insight` on a disposable datadir copy with matching index settings, or the node reindexes; check `getaddressbalance` and `getaddresstxids`.

---

## Script checks

After a change to a build, test, or ops script or to its settings, run `./contrib/script-checks.sh` on each host in BUILD_ZERO "Scope", after `./zcutil/build.sh`. It runs each script once:

- Host detection and `make` jobs; on macOS, `/bin/bash` 3.2 stopping at the bash version check.
- `--help` of each Zero script.
- An incremental build and its log name.
- The `check-setup.sh` and `check-release.sh` receipts.
- `prune_logs` on scratch files.
- `fetch-params.sh` with the parameters present.
- `checksums.sh` on a scratch directory, `--verify`, and a line appended through `-o -`.
- `zero-conf.sh lab` into a scratch directory.
- `ops-validate.sh short`.
- The merge gate, then `--single --large` C++.
- `host-bench.sh` with `--cpp` and a short RPC script.
- The `host-bench.sh` stop sequence on a process that ignores `stop` and `TERM`.

| Host | Run | Also |
|------|-----|------|
| macOS ARM64 | `./contrib/script-checks.sh` | |
| Linux x86_64 build host | `./contrib/script-checks.sh` | `--large` and `--params` when their time, memory, and download are agreed |
| Linux with fewer than 4 cores or 6 GiB | `./contrib/script-checks.sh` | The gate log shows the automatic `--single` and `--small` notes |
| Windows | Not yet: TODO "Windows tests" | |

| Option | Effect |
|--------|--------|
| `--no-gate` | Skips the merge gate and the `--single --large` C++ run, the two longest steps |
| `--large` | Also Tier L alone (`rpc-tests.sh -L`; 3 to 4 GiB, minutes per script) |
| `--params` | Also `host-bench.sh --params`: a 741 MiB download into a scratch `HOME`, timed |

Each run writes `.build/test-logs/<stamp>-script-checks.csv` (step, exit, expected exit, wall seconds, result), `<stamp>-script-checks-host.txt`, and one log per step; compare the CSV files of the hosts step by step, and read a failed step's log. The release scripts write `artifacts/`, and `build-release.sh` needs a committed tree, so they run per BUILD_ZERO "Release" in a separate clone at a commit; `build-win.sh` and `release-win.sh` run on the Linux host with MXE.
