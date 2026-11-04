# TODO

An entry states the change; current behavior is in the cited core section, or in the entry when only the change needs it.

---

## Tracking rules

**Entries.** A bold title of one to three words, `--`, then imperative sentences; no ID or number. One entry per item, with an optional Full description.

**Sections.** Release: what the v4.1.0 release waits for, in order. After release: accepted work in subject groups. When an item lands, the core document is updated and the entry removed.

**Order.** Within a group: ready items, then postponed, then not scheduled; the status ends the entry. An item that waits for another starts with "After item X".

---

## Release

Tasks for v4.1.0, in order; procedures in BUILD_ZERO "Release". The Linux, macOS, and Windows archives of Zero and Zerowallet are built at the `v4.1.0` tags.

1. **Signing decision** -- Choose for v4.1.0: ship as built (`SHA256SUMS` and Windows unsigned, macOS ad-hoc); add a detached signature of each `SHA256SUMS`, which needs a key holder and a published fingerprint and leaves the archives unchanged; or also Authenticode and a Developer ID with notarization, which repackage Windows and macOS. Full scope: item "Release signing".
2. **Release notes** -- Complete `doc/release-notes/release-notes-4.1.0.md` here and in Zerowallet.
3. **Commits** -- Commit the documents and release notes on `zero-410` and `zerowallet-410` and push; the `v4.1.0` tags stay on the built commits.
4. **Checksums** -- Write and verify one `SHA256SUMS` over the Zero and Zerowallet archives (BUILD_ZERO "Checksum"), attached to both releases, with the signature of task 1.
5. **GitHub releases** -- Publish Zero and Zerowallet v4.1.0 with their notes.
6. **Master** -- Fast-forward Zero `master` to `zero-410`. Zerowallet `master` shares no history with `zerowallet-410`: tag it `archive/master-2025`, then set it to `zerowallet-410`.
7. **Announcement** -- Announce both releases with links to the GitHub releases and `SHA256SUMS` on the channels chosen.

---

## After release

### Documentation

- **Number sources** -- Give each measured number in the documents the command that regenerates it, beside the number, as README "Paths" does; missing in TEST_ZERO "Run" timings, README "Optional CPU mining" solver memory, and Full descriptions "Test speed", "Benchmark clarity", "Parameter acquisition", and "Version tooling".
- **Docs lint** -- After item "Number sources", check in `contrib/run-tests.sh` that links and section references resolve to existing titles, documents other than README are ASCII, headings have no parenthetical or "Title: list" form, named files exist, and documented commands run.
- **Recovery costs** -- Measure time, disk, and memory of each README "Recovery" option on a mainnet datadir copy and on `ops-validate.sh` snapshots; add them and the covering tests (`doc/Reindex_Rescan.csv`) to that section.
- **Chain bootstrap** -- Document block import (`-loadblock`, auto-import), snapshot sourcing, and verification; linearize in `contrib/linearize/`.
- **Pool guidance** -- Write a pool section: coinbase rules, identification, relay, transaction policy, and the s-nomp recipient fix; postponed.
- **README claims** -- Back the README feature headings (fast and zero-cost transactions, ASIC resistance, unique algorithm) with sources, or reword them; kept as branding for now.

### Wallet and RPC

- **Peer RPC during rebuild** -- Serve `getpeerinfo` during a witness rebuild (README "Refusals"), waiting for `cs_main`, so monitors and `connect_nodes` do not get -33; release note.
- **Const wallet reads** -- Continue const conversion of wallet-tx read paths.
- **getalldata cost** -- Measure and cut per-call work, per Full description "getalldata cost".
- **Wallet interface** -- After item "getalldata cost", extend README "RPC" into the contract Zerowallet links to: the calls and arguments it uses, retry rules, `zero.conf` keys, paths, and a node-wallet version table; then align the `zero.conf` Zerowallet writes (`rpcworkqueue`, `txindex`, `keeptx*`, `safekey`, macOS directory) in a coordinated Zerowallet release; under consideration.
- **Sprout RPCs** -- Decide each Sprout RPC's disposition with its test depth in `doc/RPCs.csv`, then remove the code of RPCs that leave, starting with the compiled-out raw JoinSplit RPCs, with a Boost case asserting -32601 for them in the default build. The accounts RPCs stay deprecated until Zerowallet lists transparent addresses with `listreceivedbyaddress`; postponed.
- **Chain statistics** -- Fix and test the shielded fields of `getchaintxstats`, per Full description "Chain statistics"; postponed.

### Node operation

- **Reindex safeguards** -- Refuse a `reindex=` line in `zero.conf` and an unforced index-setting mismatch unless `-reindexforce`; skip the wallet replay below a height.
- **Conf checks** -- Check that every key in `contrib/zero.conf` and `contrib/conf-templates/` is a parsed option with the default `zerod -help` and `-help-debug` show; add a default column to `doc/Options.csv`; run the check in `contrib/run-tests.sh` and `zcutil/check-release.sh`. `contrib/tools/inventory-check.py` counts commented-out `GetArg` calls and so missed `prune` and `txindex`: parse live code only.
- **Lab setup** -- Share one datadir and configuration setup across the `ops-validate.sh` labs, the templates, the RPC test cache, and height-bounded labs; exercise each template; replace the two Zerowallet steps of TEST_ZERO "Operational checks" with one run that copies the wallet in and syncs a datadir copy on lab ports.
- **Chain diagnostics** -- Port the tools in Full description "Chain diagnostics"; postponed.

### Network and P2P

- **Tor compile-out** -- Add `--disable-tor` to compile out Tor control, separate from I2P.
- **Peer discovery** -- The fixed-seed fallback `src/chainparamsseeds.h` and its sources `contrib/seeds/nodes_main.txt` and `nodes_test.txt` are empty, and `contrib/seeds/README.md` describes Bitcoin Core 0.10 seeds. Review the DNS seeds in `vSeeds` (`src/chainparams.cpp`) and their records, add a crawling seeder that publishes only live nodes, fill the fallback from long-running nodes each release, and rewrite the README.
- **Peer defenses** -- Port from Bitcoin Core after 0.12, each with its functional test: the per-peer `addr` rate limit with `getpeerinfo` counters (also in zcashd), feelers and test-before-evict, block-relay-only connections, anchors, and `-asmap`; postponed.
- **Block relay** -- Port `sendheaders` (BIP 130); postponed.

### Consensus

- **Zeronode review** -- Work through doc/zeronodes.md "Review" and decide whether the spork, SwiftTX, and budget code stays, shrinks, or goes; the decision resolves the TODO markers in `src/zeronode/` and `src/rpc/zeronode.cpp`; postponed.
- **Time adjustment** -- Port zcashd's `-maxtimeadjustment` (v2.1.1-1) and its warning-only form (v2.1.2) over README "Clock": the node uses its own clock, `getpeerinfo` keeps `timeoffset`, and warnings report a large median offset; add `timedata_tests` cases and state in "Clock" that NTP is required; postponed.
- **Difficulty review** -- Model Digishield with ZERO_COIN "Chain" parameters against LWMA and ASERT on recorded chain data, and decide on a change in a network upgrade; postponed.
- **Reorg defenses** -- After item "Checkpoint update", publish confirmation guidance for exchanges, then decide on a consensus defense; not scheduled.

### Mempool and fees

- **Fee policy** -- Decide on a conventional fee (ZIP 317) with the ZIP 401 constants, free relay and coin-age priority, and mempool limits for zero-fee and never-expiring transactions; postponed.
- **Refusal analysis** -- Count transactions refused from peers by cause and report the counts through RPC; postponed.

### Mining

- **Coinbase tag** -- Add `-coinbasetag=<text>`, appended after the height by the miner and the `coinbasetxn` template (`COINBASE_FLAGS`, `CreateNewBlock` in `src/miner.cpp`) within the 100-byte coinbase input limit.
- **Stats tools** -- Give `chain_stats.py`, `decode_coinbase.py`, and `block_rate_replay.py` one shared RPC module; run `--help` and `py_compile` of each in `contrib/run-tests.sh`; postponed.

### Monitoring and logging

- **Peer monitoring** -- After evaluating Bitcoin Core (tracepoints, message capture, log rate limit, `logging`), zcashd (`setlogfilter`), and bmon, report through RPC and a periodic summary line: connections by direction, connect, disconnect, and ban events with reasons, per-peer message and byte counters, and address-manager health. Per-event lines stay under `-debug=net`; the `receive version message` line and `-logips` stay.
- **Log microseconds** -- Port `-logtimemicros`: read it in `init.cpp`, list it in `-help-debug`, and append `GetTimeMicros` microseconds in `LogTimestampStr` (`src/util.cpp`); only the unused flag `fLogTimeMicros` exists; postponed.

### Code text

- **Fee wording** -- Apply CONTRIBUTING "Development fee naming" to the `getblocksubsidy` help (`src/rpc/mining.cpp`), the `founders reward missing` log text (`src/main.cpp`; the reject reason stays), and Zero-written comments in `src/main.h`, `src/main.cpp`, `src/consensus/params.h`, the regtest section of `src/chainparams.cpp`, `src/zeronode/budget.cpp`, and `src/test/rpc_wallet_tests.cpp`.
- **Upstream names** -- Review the upstream names in CONTRIBUTING "Vendored subtrees" that send users to Zcash: the bug URL in `configure --help`, the security page in `zerod -help` and the man pages, and `doc/man/zcash-fetch-params.1`. A Zero copyright line is a separate decision.

### Tests

- **Witness rebuild coverage** -- Test `-walletwitness=rebuild` and bring the GTest row of TEST_ZERO "Held scripts" into the merge gate.
- **Zero RPC depth** -- Test the shielded outputs and filter types of the zs_* RPCs, `getsupply` against the emission schedule (its help says "coin supply"; it returns the scheduled mint), the Sapling witness RPCs, and mined-transaction History in `getalldata`.
- **Test filters** -- One script list and one set of names per tier across the runners, per Full description "Test filters".
- **Test speed** -- After item "Test filters", which reworks the same `--jobs` option, cut the serial RPC run and the merge gate, per Full description "Test speed".
- **Fuzz harness** -- Add libFuzzer targets under `src/fuzz/`.
- **Base58 vectors** -- Port zcashd's two-byte address prefixes to `contrib/testgen/gen_base58_test_vectors.py`, regenerate `src/test/data/base58_keys_*.json`, and confirm `base58_tests` with Zero's prefixes; postponed.
- **Test conversion** -- Convert the TEST_ZERO "Held scripts" rows except Obsolete, Retired Sprout, and GTest, each promoted after five clean serial runs: the height and maturity rows with the helpers of TEST_ZERO "Writing tests for Zero"; Python-solved blocks with the `ZERO_PoW` personalization in `test_framework/equihash.py`; then `getblocktemplate_proposals` and `smartfees`; then Fork warnings, adapted to the block version floor and without `-alertnotify`; postponed.
- **Python cleanup** -- Adopt a format and lint check for Zero's Python, share helpers in `contrib/stats` and `contrib/tools`, and unify script names and headers; postponed.
- **Benchmark clarity** -- Fix `zcbenchmark` help and types, record samples, guard miner memory, and validate tromp, per Full description "Benchmark clarity"; postponed.

### Build and packaging

- **Toolchain versions** -- Verify GCC, Rust, Python, and autotools per build OS, record them in BUILD_ZERO "Requirements", and check them in `zcutil/check-setup.sh`; decide the Linux Rust default (pinned 1.32.0 unless `RUST_USE_SYSTEM=1`) and the minimum Rust for `librustzcash`.
- **Windows hardening** -- Pass `--enable-hardening` in `run_configure_win` (`build-win.sh`) with the flags MXE `x86_64-w64-mingw32-g++` accepts (`-z relro` and `-z now` are ELF-only), and confirm the stack protector in `zerod.exe`; needs the MXE host.
- **Linux package** -- Add man pages, the example `zero.conf`, and bash completions to the `.deb` (`zcutil/release-linux.sh`), and the example `zero.conf` to the macOS and Windows archives.
- **AMQP removal** -- Remove AMQP (`src/amqp/`, the Proton recipe in `depends`, `contrib/amqp/`, `proton_test.py`, `--enable-proton`), as zcashd did; ZMQ stays.
- **Windows ZMQ** -- Review enabling ZMQ in Windows builds (`build-win.sh` passes `--disable-zmq`): need, implementation, tests.
- **WSL2 build** -- Build, test, and run `zerod` in WSL2 with Ubuntu 24.04 per BUILD_ZERO "Linux", in the Linux file system rather than under `/mnt/c`, and record the result and any steps that differ; not tried yet.
- **Windows tests** -- Run the C++ tests on Windows and give the RPC tests a runner that works there, per Full description "Windows tests"; not tried yet.
- **Contrib cleanup** -- Remove the tools in contrib/README.md "Legacy" marked "Contrib cleanup" with their entries; replace `contrib/init/` with one `zerod.service`; rename the bash completions to Zero's binaries and install them from the `.deb`.
- **Params mirror** -- Make a Zero-controlled copy of the three parameter files the primary source of `fetch-params.sh`, with GitHub release assets second and zcashd's host and IPFS as fallbacks; verify names and checksums.
- **Script precedence** -- Decide how environment variables and options combine in the build, release, and ops scripts, per Full description "Script precedence"; postponed.
- **Parameter acquisition** -- Decide where `zerod` and Zerowallet get the proving parameters, per Full description "Parameter acquisition"; postponed.

### Release process

- **CI workflows** -- After Release task "Master", replace the `master` workflow with `tests.yml` and extend it, per Full description "CI workflows"; postponed.
- **Version tooling** -- Add `zcutil/set-version.sh` as the one way to set the version, per Full description "Version tooling"; postponed.
- **Release signing** -- Decide the `SHA256SUMS` signature method and key holder; sign Windows with Authenticode (`release-win.sh --sign-pkcs12`) and macOS with a Developer ID and notarization (`release-macos.sh --sign --notarize`), for Zero and Zerowallet; add the sign and verify commands to BUILD_ZERO "Release"; postponed.
- **Ubuntu 18.04 build** -- Build, test, and package the Linux release on Ubuntu 18.04, or on 20.04 if 18.04 fails, so miners, pools, and exchanges that stay on older systems get a release that runs there, per Full description "Older Ubuntu"; postponed.
- **Old pre-releases** -- After item "Ubuntu 18.04 build", delete the GitHub pre-releases `v4.0.1-RC-18` and `v4.0.1-RC-24` and their tags on the GitHub Releases and Tags pages; postponed.
- **Deprecation baseline** -- Decide whether each release sets `APPROX_RELEASE_HEIGHT` to its height, as zcashd does, and the window length (BUILD_ZERO "Release constants"); v4.1.0 inherits an earlier release's shutdown height. Drop the change-history comment in `src/deprecation.h` with the next edit; postponed.
- **Checkpoint update** -- Add a mainnet checkpoint and raise `nMinimumChainWork` (BUILD_ZERO "Release constants") from a block well below the tip: its hash from `getblockhash` on two independently synced nodes, the transaction count and rate from `getchaintxstats`, and `chainwork` from `getblockheader`; postponed until the effects are known, pools and exchanges are coordinated, and a node on a refused branch can be detected and recovered.

### Long-term

- **LevelDB update** -- Update `src/leveldb` from 1.18 to 1.22, as Bitcoin Core and zcashd did, restoring block-cache usage in `getdbinfo`, with 32 MiB table files (`max_file_size`, as `DBWRAPPER_MAX_FILE_SIZE`) so the block index and chain state fit the table cache. Keep `max_open_files` at 256 per database (`GetOptions` in `src/dbwrapper.cpp`): on 64-bit hosts cached tables are memory-mapped without descriptors, up to 1,000 mappings per process shared by `blocks/index`, `chainstate`, and `sporks`, and 1,000 per database, as in Bitcoin Core, would pass that limit and take descriptors from the 150 that `init.cpp` reserves. Replace the `init.cpp` comment, which cites Pirate's value and claims a `ulimit -n` need, with that reason; not scheduled.
- **OpenSSL 3** -- Move from OpenSSL 1.1.1w to 3.x, or remove it as Bitcoin Core did. Call sites: wallet encryption in `src/wallet/crypter.cpp` (`EVP_BytesToKey`, AES-256-CBC through `EVP_*`), `OPENSSL_cleanse` in `src/support/cleanse.cpp`, locking and config setup in `src/util.cpp` (`CRYPTO_set_locking_callback`, `OPENSSL_no_config`, no-ops since 1.1.0), `BN_*` in `src/test/bignum.h`, and includes only in `src/init.cpp` and `src/zeronode/obfuscation.cpp`; not scheduled.

---

## Full descriptions

### getalldata cost

Call behavior: README "getalldata". Per call the node walks `mapWallet` and the transaction archive, decrypts shielded notes, sorts history, and builds JSON, and keeps no per-datatype statistics. Zerowallet polls every 30 s but calls `getalldata 0 2 50 true` only on a new block; no other known caller exists.

1. **Poll cost** -- Measure both datatypes on a wallet with many transactions and archived entries (wall time, -34 rate at a fixed interval), document the cadence, and decide on the tip cache. Splitting balance and History polling is a Zerowallet change.
2. **Tip cache** -- In-process tip and dirty cache. **Single walk**: insert History keys during the balance walk. **Decrypt review**: IVK decryption cost.
3. **Helpers** -- The remaining shared parse and filter helpers.
4. **Address keys** -- Key `addressBalances` by destination and encode once at JSON output.

### Chain statistics

The shielded statistics stay: they measure how much of the chain is private. `-zindex` (README "Index settings") stores eleven counters per block in `CBlockIndex` (`src/chain.h`). Nothing in this tree, Zerowallet, or the explorer calls `getchaintxstats` or enables `-zindex`; `reindex_db_flags.py` and `reindex_tests` cover only its index flag.

1. Remove `notarizations`, `notarization_txrate`, and the notarization term of `organic`: they count Komodo notarizations, whose detection in `src/main.cpp` is commented out, so they are always 0.
2. Count nullifiers from `pcoinsTip` instead of `CWallet::NullifierCount` through `g_zeronodeWallet`, which gives 0 with `-disablewallet`; rename or document `shielded_pool_size` as a note count.
3. Port Bitcoin Core `_test_getchaintxstats` (`rpc_blockchain.py`) for the base fields; add a regtest script with `-zindex` that mines shielding, fully shielded, and deshielding transactions and checks each counter and rate, with and without `-disablewallet` and after `-reindex`. Hush has no test; Pirate checks the schema only.
4. Measure `-reindex` time and block-index size with `-zindex` on a mainnet datadir copy and add them to README "Index settings".

Steps 1 and 2 change RPC output and need a release note.

### Chain diagnostics

Additions to README "Chain diagnostics"; presence per project in `doc/RPCs.csv` and `doc/Options.csv`. All from Bitcoin Core; `setlogfilter` also from zcashd.

| Tool | Use here |
|------|----------|
| `getblockstats` | Fees, transaction counts, and coinbase totals per block, replacing the spent-output lookups of the coinbase audit |
| `-reindex-chainstate` | Rebuild the chain state without the block index |
| `dumptxoutset`, `loadtxoutset` | Unspent-output snapshot, with item "Chain bootstrap" |
| `scantxoutset` | Outputs of payout or fee addresses without a wallet or the Insight index |
| `getblockfrompeer` | Fetch a stale block for fork attribution |
| `-stopatheight` | Reproducible snapshots and `ops-validate.sh` |
| `-persistmempool`, `savemempool` | Keep the mempool across restarts |
| `logging`, `setlogfilter` | Debug categories at runtime, with item "Peer monitoring" |
| `getindexinfo` | Sync state of the transaction and Insight indexes |
| `uptime`, `getmemoryinfo`, `getrpcinfo` | Node health |

### Test filters

Now: `rpc-tests.sh` keeps the legacy `testScripts` and `testScriptsExt` arrays beside the tier arrays; groups (`gate`, `pass`, `large`, `debug`, `retired`, `fail`), `rpc-tests.sh` flags, and `contrib/run-tests.sh` modes (`--all`, `--fail`, `--rpcfail`, `--suite`, `--large`) name tiers differently. Helper modules (`wallet_shieldcoinbase.py`, `mergetoaddress_helper.py`, `tx_expiry_helper.py`) are unmarked; `script_test.py`, `proton_test.py`, and `wallet_shieldcoinbase_sprout.py` are in no tier; nothing checks `test_tier_inventory.csv`. In `qa/zcash/test_filters.sh`, `BOOST_PASS_EXCLUDE` is a `--run_test` expression and `GTEST_PASS_EXCLUDE` a negative GTest filter that `full_test_suite.py` calls `GTEST_PASS_FILTER`.

Port from Bitcoin Core `test/functional/test_runner.py`: `BASE_SCRIPTS` and `EXTENDED_SCRIPTS` as one list per tier; `NON_SCRIPTS` for helpers; `check_script_list`, failing on a test file in no list, instead of the hand-made CSV; `check_script_prefixes` (`wallet_`, `rpc_`, `p2p_`, `mempool_`, `feature_`); `--portseed` per job with `--jobs`, `--filter`, `--exclude`, and `--failfast`. Unify the names and name the C++ filter variables alike. Replace the `Bfail`, `Efail`, and retired groups with one excluded list whose entries carry a reason: `port` (needs Zero parameters, maturity 720, or Python 3), `heavy` (memory or duration), `resource` (disk size or fee estimator), `retired` (Sprout era or manual testnet). Decide whether the retired Sprout scripts and the Boost and GTest exclusions are kept, rewritten, or removed.

### Test speed

Baseline in TEST_ZERO "Run". The run mostly waits: on a 2-vCPU host the RPC scripts take 1.8 times as long as on ARM64 macOS, CPU-bound Boost suites 1.6 to 2.2 times, timer-bound scripts the same, and Sprout-proof scripts 3.3 to 4.1 times, since the prover uses every core. Measure each step with a rerun, in order:

1. **Polling** -- `sync_blocks` and `sync_mempools` (300 call sites) and `wait_and_assert_operationid_status_result` (70) in `test_framework/util.py` poll once per second, and `wait_for_daemon_rpc` waits through `zero-cli -rpcwait`, which retries each second (300 start and stop sites). Poll every 0.1 s, 0.2 s for operations, and replace `-rpcwait` with a Python `getblockcount` poll; `walletbackup` (62 s), `wallet_archive` (55 s), and `zapwallettxes` (19 s) gain most.
2. **Concurrency** -- Run `./contrib/run-tests.sh --jobs=4` three times; keep the `paymentdisclosure` restriction only with a captured cause, else extend `--jobs` from Tier A to all pass tiers at 4 to 6 jobs (scripts stay under 2 GiB).
3. **Keypool** -- Boost `TestingSetup` (`src/test/test_bitcoin.cpp`) loads a wallet per case and fills a 100-key keypool, 0.6 s for each of 85 RPC cases. Time one case with `-keypool=1` in the fixture and set it if it holds; use one fixture per suite where cases share no state. Sapling proofs stay.
4. **C++ split** -- Shard GTest with `GTEST_TOTAL_SHARDS` and `GTEST_SHARD_INDEX`; run the Boost RPC suites as separate `test_bitcoin --run_test=<suite>` processes with their own temporary directories.
5. **Tier moves** -- Move `paymentdisclosure`, an experimental feature that works only on Sprout JoinSplits, from Tier A to B for gate duration: about a quarter of the gate on macOS and half on a 2-core host. The `GTEST_SPROUT_PROOF` tests take two thirds of the GTest CPU time and 3 GiB: they run only with `--large`, alone; decide whether the release run uses `--large` or they leave with item "Sprout RPCs"; postponed. The scripts that create Sprout notes stay while wallets can create them.
6. **Cache and timers** -- 51 scripts mine 721 blocks from an empty chain to a spendable coinbase: add a matured clean-chain cache at height 721 or more. Check whether `mergetoaddress_helper.py` tests its input limit with fewer than 1,000 blocks. Add regtest-only zeronode sync timers for `zeronode_startalias` (105 s, `ZERONODE_SYNC_TIMEOUT` in `src/zeronode/zeronode-sync.h`). Size each from measured savings.
7. **Host comparison** -- Run `contrib/host-bench.sh --cpp --script mergetoaddress_sapling` on each test host and keep the results with the host (ARM64 macOS: Sprout proof 3.9 s, Sapling spend 0.32 s, output 0.047 s, verify 2.4 ms, parameter load 0.6 s, Boost alone 81 s, GTest alone 22.5 s at 3.9 cores, `mergetoaddress_sapling` 106 s: 40 s blocks, 40 s wallet writes, 26 s operations). Then explain per script, from operation counts and node `debug.log` timestamps (`--nocleanup --tracerpc`): `mergetoaddress_sapling` (143 s against 118 s, low for a proof script), `wallet_archive` (52 s against 58 s, faster on Linux), the scripts that mostly start nodes at 2.5 to 3 times (`signrawtransaction_offline`, `mempool_resurrect_test`, `txindex`, `zeronode_coinbase`, `reindex_shielded`, `wallet_witness_defer`), and `rpc_coverage_probe` (38 s against 7 s), whose `zcsamplejoinsplit` probe builds one Sprout JoinSplit proof.
8. **Measurement** -- Write `<stamp>-host.txt` (`uname -srm`, cores, memory, git head); add CPU seconds (user and system, script and its nodes) beside wall seconds in `<stamp>-rpc-times.csv`, so waiting and computing scripts separate; write `<stamp>-cpp-times.csv` from the per-case times already in the logs (GTest `(N ms)`, Boost `testing time`); record the exit status and any signal of each step, so a stopped run shows why; make timing runs with `--single`, since Boost and GTest in parallel share the cores and distort both; record one default and one `--all` run per test host; postponed.

Fixed costs: `getblocktemplate_longpoll` (71 s) waits out the long-poll timeout; `mergetoaddress_sapling` (105 s) builds Sapling proofs; `txn_doublespend` runs twice for two paths.

### Benchmark clarity

`zcbenchmark` (`src/zcbenchmarks.cpp`, help in `src/wallet/rpcwallet.cpp`), measured on ARM64 macOS.

1. **Help** -- List each type with unit (seconds, microsecond resolution), third parameter, network, and input; `verifyequihash` and `solveequihash` use (192,7) on every network.
2. **Defective types** -- Fix or remove:

   | Type | Defect | Measured |
   |------|--------|----------|
   | `parameterloading` | Error -3: Sprout parameters removed | -- |
   | `validatelargetx` | Default 11,130 inputs fits Zcash's 2 MB; Zero's 200,000-byte limit (`MAX_TX_SIZE_COSMOS`) allows about 1,110; setup grows with the square of the inputs | 1,000 inputs: 28 to 31 ms timed, 0.5 s wall; 11,130: 0.34 s timed, 51 s wall |
   | `incnotewitnesses`, `incsaplingnotewitnesses` | The timed `ChainTip` takes the initial-download branch and only walks wallet notes; the Sapling variant times an empty block | 3, 26, 320 us at 100, 1,000, 10,000 transactions |
   | `listunspent` | A fresh node has no outputs | 1 us |

3. **Sizing table** -- Setup is untimed and can be 150 times the timed operation, and `ops-validate.sh` records whole seconds per command. Record each sample with sub-second times, then add to TEST_ZERO "Operational checks" per type: the parameter and sample count (10, 100, or 1,000) giving timed samples between 100 ns and 10 s, wall time per sample, and peak RSS.
4. **Miner limits** -- Warn or refuse in `GenerateBitcoins` (`src/miner.cpp`) when threads times the solver memory of README "Optional CPU mining" exceeds physical memory; tromp checks cancellation only between rounds, so an out-of-memory miner does not stop.
5. **Tromp validation** -- Regtest is (48,5) and mainnet cannot mine in isolation (`nMinimumChainWork`, `fMiningRequiresPeers`). On two connected testnet lab nodes, mine with one tromp thread for 180 s (24 solver runs, 4 blocks) and validate on the other, checking every solution, not only those meeting the target. Then run README "Optional CPU mining" on a synced mainnet node with one thread and add it to TEST_ZERO "Release bar".

### Script precedence

Proposal, not decided: an environment variable overrides the matching option, which overrides the default; each replaced value is printed, and CONTRIBUTING states the rule.

| Setting | Environment | Option | Wins now | Change |
|---------|-------------|--------|----------|--------|
| MXE root, `build-win.sh` | `MXE_ROOT` | `-m`, `--mxe` | environment | None |
| Make jobs, `makeargs_from_argv` in `fzero.sh` | `FZERO_MAX_JOBS` | `-jN` | option | An exported value also caps `-jN`; the built-in default 8 does not |
| C++ flags, `run_configure_native` in `build-native.sh` | `CXXFLAGS` in `CONFIGURE_FLAGS` | script `CXXFLAGS='-g'` | script | Pass `-g` before `$CONFIGURE_FLAGS`; update the BUILD_ZERO "How the build works" variable table |
| C++ flags and configure options, `run_configure_win` in `build-win.sh` | `CXXFLAGS`, `CONFIGURE_FLAGS` | script defines | script; both ignored | Append them after the required defines and options |
| Signing identity, `release-macos.sh` | `ZERO_CODESIGN_ID` | `--sign` | option | `SIGN_ID="${ZERO_CODESIGN_ID:-$2}"`; help text |
| Notary profile, `release-macos.sh` | `ZERO_NOTARY_PROFILE` | `--notarize` | option | Same form; help text |
| Snapshot, `contrib/ops-validate.sh` | `ZERO_OPS_SNAP` | `--snap=`, `snap=` | option | `SNAP` from the environment first, both forms |

Settings with one source need no change: `CC`, `CXX`, `MAKE`, `HOST`, `BUILD`, `PYTHON`, `MACOSX_DEPLOYMENT_TARGET`, `RUST_USE_SYSTEM`, `ZERO_LOG_KEEP`, the other `ZERO_OPS_*`, and the internal `VERSION_OVERRIDE`, `EXPECT_REF`, `LOG_FILE`.

Risk: a stale export replaces a value a script or documented command passes; an exported `CXXFLAGS` changes release binaries (`config.log`) and an exported `ZERO_CODESIGN_ID` signs with another identity (`codesign --verify`); the printed replacement shows both.

Verification: on Linux, `build.sh -j2` with and without `FZERO_MAX_JOBS=1`, a native configure with `CONFIGURE_FLAGS="CXXFLAGS=-O1"` checked in `config.log`, `ops-validate.sh` with `ZERO_OPS_SNAP`, and a Windows rebuild with `CXXFLAGS` exported; on macOS, `release-macos.sh` with `ZERO_CODESIGN_ID` and `--sign` both given.

### Parameter acquisition

Current download and load: BUILD_ZERO "Build". Zerowallet downloads the same files itself (`kParamFiles` in its `connection.cpp`), a second list of names and digests, until this is decided.

| Option | For | Against |
|--------|-----|---------|
| Wallet download, current | Works now; progress in the wallet | Second copy of file list and digests |
| `zerod` prints a manifest (files, sizes, digests, URLs) | `zerod` owns the facts; no network code in `zerod` | Zerowallet still downloads |
| Zerowallet runs `zero-fetch-params` | No second copy | Not in the Windows package; needs bash and curl or wget; no progress in the wallet |
| `zerod` downloads before `ZC_LoadParams` | One implementation for every caller | libcurl and network code in node startup |
| Built-in Sapling parameters; Sprout file read only for Sprout proofs | No download for normal use | librustzcash and Rust update; binary 49 MiB larger; Sprout spends still need 692 MiB |
| Files in the release packages | No download | Packages 741 MiB larger; `zerod` needs a search path |

References: Pirate `src/params.cpp` (`checkParams`, `downloadFiles` before `ZC_LoadParams`: libcurl with resume, SHA-256, progress through warmup messages, all files hashed at every start). zcashd 5.7.0 (`dc5e4211a`): crate `wagyu-zcash-parameters` 0.2.0 feeds `zksnark_params` in `src/rust/src/init.rs`, `sprout-groth16.vk` (1,828 bytes) is compiled in with `include_bytes!`, and `prove` in `src/rust/src/sprout.rs` opens `sprout-groth16.params` only for a Sprout proof; Zebra does the same with `zcash_proofs` feature `bundled-prover`. Zero's librustzcash is pinned at `06da3b9`. Hush `src/init.cpp` searches `.`, `/usr/share/hush`, `..`, `./Contents/MacOS/`, then `~/.zcash-params`.

### Windows tests

Now: Windows binaries are cross-built with MXE, and the release bar starts `zerod.exe` once under Wine (`release-win.sh`). `rpc-tests.sh` and `contrib/run-tests.sh` are bash, and `test_framework` stops nodes with POSIX signals and builds POSIX paths, so no test suite runs on Windows. WSL starts Windows `.exe` files from bash, and with `networkingMode=mirrored` in `.wslconfig` (Windows 11 22H2 or later) WSL and Windows reach each other on `localhost`; `wslpath -w` converts paths.

1. **C++ tests** -- Check whether `build-win.sh` builds `test_bitcoin.exe` and `zero-gtest.exe`; run them under Wine in `release-win.sh` beside the start check, and natively on a Windows host from PowerShell. Needs no POSIX layer.
2. **Start check from WSL2** -- On a Windows 11 host, run the `release-win.sh` start check (version, regtest start, `getblockchaininfo`, `stop`) from WSL2 bash 5 against `zerod.exe`, with its data directory passed through `wslpath -w`.
3. **Cross-platform RPC runner** -- After item "Test filters" ports Bitcoin Core `test/functional/test_runner.py`, which Bitcoin Core also runs natively on Windows: adapt `test_framework` to stop nodes through RPC `stop` and `Popen.terminate` instead of signals, find `zerod.exe` and `zero-cli.exe` by suffix, build paths with `os.path`, and skip the POSIX-only scripts (`/proc`, ZMQ) on Windows. Run it with Windows Python 3.10 or later against `zerod.exe`.
4. **Runner split** -- `contrib/run-tests.sh` stays the Linux and macOS entry; Windows runs the Python runner and the C++ executables directly.

### CI workflows

Current workflows: CONTRIBUTING "Continuous integration". In order: run `tests.yml` on the release branch (add it to `on.push.branches`, or open the `zero-410` -> `master` pull request); after the merge, `tests.yml` replaces `Zero_Linux_CI.yml`; cache `depends/built` and the parameters between runs; add an `--all` job; add build and gate jobs on hosted `ubuntu-22.04` and in an `ubuntu:20.04` container; add macOS and Windows cross-build jobs. Tier L stays out of CI.

### Version tooling

Proposed `zcutil/set-version.sh X.Y.Z[-rcN]` sets the defines of BUILD_ZERO "Version", reads the version back, and with `--build` runs `make` and `gen-manpages.sh` and checks `zerod -version`; the decoding in `check-release.sh` moves to `zcutil/fzero.sh` to be shared.

Elsewhere: zcashd `zcutil/make-release.py REVISION RELEASE RELEASE_PREV RELEASE_FROM RELEASE_HEIGHT` (803 lines of Python 3 with unit tests, plus `release-notes.py`; Pirate carries the same) bumps version and release height, builds, regenerates man pages, release notes, and the Debian changelog, checks tools, tags, version order, and a clean tree, sets `IS_RELEASE` false below build 50, and commits after each phase. Bitcoin Core edits `CLIENT_VERSION_*` in `CMakeLists.txt` by hand; Hush edits `configure.ac` by hand. Zero has no gitian descriptors, book, or Debian changelog, writes release notes by hand, and keeps git writes with the operator, so only the tag and order checks and the `IS_RELEASE` rule apply. To decide: this design, or a trimmed port of `make-release.py`.

Design:

1. Move the version defines and `_CLIENT_VERSION_IS_RELEASE` to `build-aux/version.m4`, included by `configure.ac` before `AC_INIT`; the script writes the whole file through a temporary file and `mv`, matching nothing.
2. Set `_CLIENT_VERSION_IS_RELEASE` to `false` below build 50.
3. Refuse a version that already has a tag or sorts below the latest tag (`git describe --tags --abbrev=0`).
4. `--height N` writes `APPROX_RELEASE_HEIGHT` once item "Deprecation baseline" decides it changes per release.
5. BUILD_ZERO "Release" uses the script in "Version" and the command lists.
6. `check-release.sh` takes the version from `configure.ac` when `--release` is not given.
7. Documents and help text use `vX.Y.Z` and `-rcN` placeholders.

### Older Ubuntu

The floor is in BUILD_ZERO "Scope": a 24.04 build needs `GLIBC_2.28` and `GLIBCXX_3.4.26` or newer (`objdump -T src/zerod | grep GLIBC`), and `contrib/devtools/symbol-check.py` caps symbols at the 24.04 versions (`MAX_VERSIONS`, glibc 2.39). `release-linux.sh` writes `Depends: libc6 (>= 2.27)` whatever the build host, so a 24.04 package installs on 18.04 and `zerod` does not start. The `v4.0.1-RC-18` pre-release was built on 18.04. Elsewhere: Bitcoin Core 28 builds with Guix against glibc 2.31 (Ubuntu 20.04 and newer; 27.x was the last for 18.04); zcashd 6.2 supports 22.04, having dropped 18.04 in 5.6 and 20.04 in 6.2.

| Area | Ubuntu 18.04 | Consequence |
|------|--------------|-------------|
| Python | 3.6 | Below the 3.10 of BUILD_ZERO "Requirements"; needs a source build or third-party package |
| Compiler | GCC 7.5 | `depends` (Boost 1.88, librustzcash with Rust 1.32.0) not verified |
| CI | -- | No hosted runner; no `actions/checkout` in a container (CONTRIBUTING "Continuous integration") |
| Windows cross-build | Wine 3.0 | MXE and the `release-win.sh` Wine start not verified |
| Time sync | systemd 237 | Other commands (README "Clock") |
| Shell | bash 4.4 | Meets the bash 4 minimum of `zcutil/fmessage.sh`; scripts are not yet run under it |

Alternative to decide first: make 22.04 the floor, build releases in an `ubuntu:22.04` container, set `MAX_VERSIONS` to its versions, and add a 22.04 CI build. Plan: try 18.04 first and fall back to 20.04 (glibc 2.31, bash 5.0, Python 3.8, which is below the required 3.10 as on 18.04). On an 18.04 host, VM, or `ubuntu:18.04` container, run `check-setup.sh` with Python 3.10, `build-release.sh`, the release bar, and `release-linux.sh`; start the binaries on 18.04, 20.04, 22.04, and 24.04. Write the `.deb` dependency from the build host (`dpkg-query -W -f '${Version}' libc6`). Record the outcome in each release's notes, "Compatibility".
