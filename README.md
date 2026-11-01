![alt text](https://github.com/zerocurrencycoin/Zero/blob/master/art/Zero%20Twitter.jpg?raw=true)

[ZERO](https://zerocurrency.io) - [Latest Release](https://github.com/zerocurrencycoin/Zero/releases/)

LAUNCH DATE - 2017-02-19

GENESIS BLOCK - 19th Feb 2017 10:26:40 UTC - `068cbb5db6bc11be5b93479ea4df41fa7e012e92ca8603c315f9b1a2202205c6`

------------------------------------------

❓ What is ZERO?
--------------

[ZERO](https://zerocurrency.io) is a privacy-focused cryptocurrency and transaction platform in the Zcash family.

[ZERO](https://github.com/zerocurrencycoin/Zero/releases/) offers strong payment confidentiality while maintaining a decentralised network on a public blockchain.

[ZERO](https://github.com/zerocurrencycoin/Zero) combines Bitcoin-style security with Zerocash-style shielded privacy. Transparent (t-addr) and shielded (z-addr) payments coexist; privacy is optional, not mandatory.

This repository is the **full node** (`zerod`, `zero-cli`, `zero-tx`), which downloads, checks, and stores the whole ZERO chain.

Wallets and exchanges are listed on [zerocurrency.io](https://zerocurrency.io); verify tickers on official channels only. Documents for each reader: [Documentation Map](#-documentation-map).

------------------------------------------

![alt text](https://github.com/zerocurrencycoin/Zero/blob/master/art/Zero%20Full%20Logo%20Long%20Black.png?raw=true)


💫 ZERO CORE FEATURES
-------------------

### •FAST TX & ZERO TX COST

### •NO ICO & NO PREMINE

### •SECURE

### •ASIC RESISTANT

### •SHIELDED TRANSACTIONS

### •UNIQUE ALGORITHM

### •DECENTRALIZED PAYMENTS

------------------------------------------

❓ Why Trust Zero?
-------------------
Zero provides decentralisation, open source, and peer-to-peer operation, with privacy as a core design goal. Trust rests on open review of the code and cryptography, not on a single vendor.

--------------

[Zero](https://zero.directory/) implements the Zerocash protocol family. More technical detail: [Zcash Protocol Specification](https://zips.z.cash/protocol/protocol.pdf).

![alt text](https://github.com/zerocurrencycoin/Zero/blob/master/art/algo%20zer%20improv.jfif)

------------------------------------------


📣 Announcements
-----------------
https://bitcointalk.org/index.php?topic=1796036.0

https://bitcointalk.org/index.php?topic=3310714.0


🔒 Security Warnings
-----------------
See important security warnings on the
[Security Information page](https://z.cash/support/security/).

**Zero is experimental and a work in progress.** Use it at your own risk.

A mainnet node shuts down at the deprecation height built into its release, about ten years after the release, and warns four weeks before; `getdeprecationinfo` reports the height.


📚 Documentation Map
--------------------

| Document | Readers | Contents |
|----------|---------|----------|
| [README.md](README.md) | Everyone | Project front page; documentatio map; install and verify releases; run a node: start, paths, configuration, index settings, RPC, recovery, clock, chain diagnostics, CPU mining |
| [ZERO_COIN.md](ZERO_COIN.md) | Miners, pool and exchange integrators | Chain parameters, block subsidy, coinbase split, emission, addresses |
| [BUILD_ZERO.md](BUILD_ZERO.md) | Contributors, maintainers | How build on Linux, macOS, and Windows works; release: version, tag, package, checksum, publish |
| [TEST_ZERO.md](TEST_ZERO.md) | Contributors, maintainers | Run the gates, layers, tiers, writing tests, held scripts, release bar, operational checks |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contributors | Workflow, review terms, coding rules, vendored subtrees, CI |
| [TODO.md](TODO.md) | Contributors, maintainers | Planned fixes, improvements, new features |
| [AGENTS.md](AGENTS.md) | LLM code agents | Git, shell, file, code, and documentation rules |
| [doc/release-notes/](doc/release-notes/) | Operators, integrators | Changes and upgrade actions per release |
| [doc/man/](doc/man/) | Operators | `zerod`, `zero-cli`, `zero-tx` manuals |
| [doc/zeronodes.md](doc/zeronodes.md) | Contributors | Zeronode, spork, SwiftTX, and budget code and its review |
| [doc/Options.csv](doc/Options.csv), [doc/RPCs.csv](doc/RPCs.csv), [doc/Reindex_Rescan.csv](doc/Reindex_Rescan.csv) | Contributors | Options and RPCs against the reference projects, with dispositions; reindex and rescan coverage; kept by `contrib/tools/` |
| [contrib/README.md](contrib/README.md) | Operators, contributors | Index of the `contrib` tools and samples |
| [contrib/conf-templates/README.md](contrib/conf-templates/README.md) | Operators | The `zero.conf` templates of `contrib/zero-conf.sh` |
| [qa/rpc-tests/README.md](qa/rpc-tests/README.md) | Contributors | One RPC test script outside the runner; framework options |

Documents under `depends/`, `src/test/`, and the vendored subtrees are upstream's.

📦 Install
--------

Release archives: [Latest Release](https://github.com/zerocurrencycoin/Zero/releases/). Linux `.tgz` and `.deb`, macOS arm64 `.zip`, Windows `.zip`, and one `SHA256SUMS`. Linux binaries run on the Ubuntu release they were built on or newer (release notes "Compatibility").

Verify in the download directory:

| Platform | Commands |
|----------|----------|
| Linux | `sha256sum --ignore-missing -c SHA256SUMS` |
| macOS | `shasum -a 256 --ignore-missing -c SHA256SUMS`; after unzipping, `codesign --verify --strict zerod`, which an ad-hoc signature passes. A browser download is quarantined until `xattr -d com.apple.quarantine zerod zero-cli zero-tx zero-fetch-params` in the unzipped folder |
| Windows (PowerShell) | `Get-FileHash -Algorithm SHA256 win-zero-v<ver>.zip` against `SHA256SUMS`; `signtool verify /pa zerod.exe` for a signed release |

The `.deb` installs package `zero` with `zerod`, `zero-cli`, `zero-tx`, and `zero-fetch-params` in `/usr/bin`; there is no apt repository, so updates install the same way:

```bash
sudo apt install ./linux-zero-v<ver>.deb
zerod -version
zero-fetch-params
```

Remove with `sudo dpkg -r zero`. Debian ranks `X.Y.Z-rcN` above `X.Y.Z`, so a release over its candidate is a downgrade: `dpkg -i` warns and installs; `apt install` asks, or needs `--allow-downgrades` with `-y`.

🔧 Building
--------

From source: BUILD_ZERO "Build" for Linux, macOS, and Windows; tests: TEST_ZERO "Run".

🔩 Running Zero
--------------------

### Start

Fetch the proving parameters once per machine with `zero-fetch-params` (`./zcutil/fetch-params.sh` in a source tree); `zerod` refuses to start without them. `zerod` also needs a `zero.conf` in the data directory; an empty one is a complete configuration:

```bash
mkdir -p ~/.zero && touch ~/.zero/zero.conf
zerod -daemon
zero-cli getblockchaininfo
```

`zerod -help`, `zero-cli -help`, `zero-tx -help`, and `man zerod` (after an install with `doc/man/`) list the options. The wallet `wallet.zero` is created in the data directory at first start; [back it up](https://github.com/zerocurrencycoin/Zero/wiki/Wallet-Backup) often. Usage follows other Zcash-family nodes: [Zcash Basics](https://zcash.readthedocs.io/en/latest/rtd_pages/basics.html).

### Paths

| Platform | Data directory | Proving parameters |
|----------|----------------|--------------------|
| Linux | `~/.zero` | `~/.zcash-params` |
| macOS | `~/Library/Application Support/zero` | `~/Library/Application Support/ZcashParams` |
| Windows | `%APPDATA%\zero` | `%APPDATA%\ZcashParams` |

`-datadir=<path>` moves the data directory, not the parameters. At mainnet height 2,567,263 the chain takes 8.4 GiB (`blocks/` 7.8, `chainstate/` 0.6) and the parameters 741 MiB; regenerate with `zero-cli getblockcount` and `du -sh blocks chainstate` in the data directory.

| In the data directory | Content |
|-----------------------|---------|
| `zero.conf`, `zerod.pid` | Configuration; process ID while running |
| `blocks/blk*.dat`, `blocks/rev*.dat`, `blocks/index/` | Blocks in 128 MiB files, undo data, block index |
| `chainstate/` | Unspent outputs |
| `wallet.zero`, `database/`, `db.log` | Wallet (Berkeley DB) and its environment |
| `debug.log`, `peers.dat`, `fee_estimates.dat` | Log, peer addresses, fee statistics |
| `.cookie` | RPC credentials, written at start, deleted at shutdown |
| `zeronode.conf`, `zncache.dat`, `znpayments.dat`, `budget.dat`, `sporks/` | Zeronode aliases, list, payment votes, budget messages, sporks |
| `onion_private_key` | Tor onion service key, only with `-listenonion` |

### Configuration

Every option has a default for a local node: `zerod` connects to peers found through DNS seeds, listens at the P2P port, serves RPC on 127.0.0.1 (ports in ZERO_COIN "Chain"), and does not mine. Command-line options override `zero.conf`.

| Source | Use |
|--------|-----|
| `contrib/zero.conf` | Every option commented out with its default, grouped by subject; uncomment only the lines to change |
| `contrib/zero-conf.sh <template>` | A complete file for one role: `prod`, `lab`, `zerowallet`, or `insight` |

`-blocknotify`, `-walletnotify`, and `-alertnotify` run their command only in builds with `-DENABLE_SYSTEM_COMMAND` in `CXXFLAGS`; release builds log and skip it. ZMQ (`-zmqpub*`, not in Windows builds) is the shell-free alternative: zcashd [doc/zmq.md](https://github.com/zcash/zcash/blob/v5.4.0/doc/zmq.md).

**Index settings.** `-insightexplorer` and `-zindex` (shielded counters for `getchaintxstats`) are off by default; the transaction index is always on, and pruning does not exist. `blocks/index` records these settings; starting with a different value on a datadir with blocks runs one `-reindex`.

### RPC

JSON-RPC over HTTP. Remote access needs `rpcbind` and `rpcallowip`. `zero-cli help` lists the calls and `zero-cli help <call>` describes one.

**Authentication.** `rpcuser` and `rpcpassword`, or the `.cookie` file, which `zero-cli` on the same host reads. A wrong password is logged and answered with HTTP 401 after 250 ms. There is no TLS; `-rpcssl` is refused.

**Capacity.** `-rpcthreads` (default 4) serve a queue of `-rpcworkqueue` calls (default 16); beyond it a call gets HTTP 503 "Work queue depth exceeded". `-rpcservertimeout` (default 30 s) closes idle HTTP requests. Shielded sends such as `z_sendmany` return an operation ID and run on `-rpcasyncthreads` (default 1); `z_getoperationstatus` reports progress, `z_getoperationresult` returns and removes the result.

**Refusals.** While the node is not ready:

| State | Served | Other calls get |
|-------|--------|-----------------|
| Startup, until "Done loading" | None | -28 with the current startup step |
| Before the first witness build | All except `z_sendmany` and `getalldata` | -31 |
| Witness rebuild | `stop`, `help`, `getblockcount`, `getblockchaininfo`, `getnetworkinfo` | -33 |

**getalldata.** Returns wallet addresses, balances, transactions, and chain state, and walks the whole wallet, so it takes seconds on a long history. One call runs at a time; a call during another, or within `-rpcdatacontinue` seconds of the last success (default 20, 0 turns the limit off), gets the soft error -34: the previous result is still current; repeat later. The argument form `0 0 0 <watch-only>` instead receives the previous result again while the tip and the wallet transaction count are unchanged, and is exempt from the time limit when they changed.

### Recovery

Pass each option once on the command line, never in `zero.conf`, where it would repeat on every start.

| Option | Use when | Effect |
|--------|----------|--------|
| `-reindex` | Block index or chain state corrupt | Rebuilds `blocks/index/` and `chainstate/` from `blk*.dat`; an interrupted run resumes |
| `-rescan` | Wallet misses transactions, or keys were added offline | Rescans the chain from genesis for the wallet and its note witnesses |
| `-zapwallettxes=1` or `=2` | Wallet holds stale or conflicting transactions | Deletes the wallet transactions and rescans; `1` keeps their metadata |
| `-salvagewallet` | `wallet.zero` corrupt | Recovers the keys into a new wallet file, then rescans |
| `-walletwitness=rebuild` | Witnesses must match the chain after `-reindex` or `-loadblock` | Rebuilds the witness cache at the tip |

`-walletwitness=ibd-defer` skips per-block witness updates during initial sync or `-reindex` and rebuilds once at the tip; RPC refuses calls meanwhile (section "RPC"). After a Berkeley DB mutex crash at start on macOS, remove `database/` and start again; `wallet.zero` is kept.

**Wallet size.** `-deletetx` (default off) deletes spent transactions older than `-keeptxfornblocks` (default 10,000) beyond the last `-keeptxnum` (default 200), every `-deleteinterval` blocks (default 1,000) during initial sync; the zs_* history calls and `getalldata` still list them from the transaction archive. `-deleteconflicttx` (default on) deletes conflicted transactions. `-consolidation` (default off) merges the Sapling notes of all addresses, or of `-consolidatesaplingaddress`, at `-consolidationtxfee` per transaction (default 0).

### Clock

`zerod` refuses a block timed more than 10 minutes ahead of its adjusted time (`time-too-new`, since Cosmos at height 620,450), and a miner's clock sets its block times. The adjusted time is the local clock plus the median peer offset; a median of 70 minutes or more is ignored, with a warning when no peer is within 5 minutes. Old blocks in a reindex or import are not affected; a host clock more than 10 minutes slow refuses new blocks until corrected.

Ubuntu runs `systemd-timesyncd` by default, accurate to milliseconds; chrony adds only reporting and stricter discipline.

| Check or setting | Command |
|------------------|---------|
| Synchronized | `timedatectl`: `System clock synchronized: yes`, `NTP service: active` |
| Offset and server, Ubuntu 20.04 and later | `timedatectl timesync-status` |
| Server, Ubuntu 18.04 (no offset shown) | `journalctl -u systemd-timesyncd --no-pager \| tail -5` |
| One-shot offset, any version | `chronyc tracking`, or `ntpdate -q time.cloudflare.com` after `sudo apt-get install -y ntpdate` |
| Servers | `NTP=` in `/etc/systemd/timesyncd.conf`, then `systemctl restart systemd-timesyncd` |
| Enable after a stop | `timedatectl set-ntp true` |
| Peer offsets | `getpeerinfo` `timeoffset` |

### Chain diagnostics

| Question | Tool |
|----------|------|
| On the best chain; which forks were seen | `getblockchaininfo`, `getchaintips` |
| Block and undo files consistent | `verifychain`, or `-checkblocks=N -checklevel=0..4` at startup |
| Coin supply adds up | `gettxoutsetinfo` plus the shielded `valuePools` of `getblockchaininfo`, against `getsupply`, the schedule |
| Transaction rate | `getchaintxstats`, `getmempoolinfo`, `getrawmempool` |
| Peer behavior | `getpeerinfo`, `-debug=net`; `setban` |
| Block connection time | `-debug=bench` |
| Leave a bad block or branch | `invalidateblock <hash>`, undone by `reconsiderblock` (hidden calls) |
| Import blocks | `-loadblock`, `-stopafterblockimport` |
| Cache use | `getdbinfo` |

### Optional CPU mining

Mainnet mining is Equihash (192,7) on a synced node with peers and a wallet or `-mineraddress`. Set `equihashsolver=tromp` in `zero.conf` before start (template `prod` does); the `default` solver is several times slower. Each thread holds one solver: 3.25 GiB for tromp, about 4 GiB for `default`. Keep threads times that well below physical memory; `genproclimit=-1` starts one thread per core, and past physical memory the node swaps, stops answering RPC, and `setgenerate false` and `stop` wait for every solver round.

```bash
zero-cli setgenerate true 1
zero-cli getmininginfo
zero-cli setgenerate false
```

`getmininginfo` shows `"generate": true` and, after the first solve, `localsolps`, solutions per second since start; `debug.log` shows `ZeroMiner started`. The miner waits without peers or during initial sync. A mainnet block at current difficulty is not expected. `gen=1` in `zero.conf` mines after a restart.

### Block explorer

Mainnet transparent address, block, and transaction search: [insight.zeromachine.io](https://insight.zeromachine.io/)
