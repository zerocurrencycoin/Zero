# Contributing to Zero

Zero is a fork of Zcash, itself a fork of Bitcoin Core, and follows the [Zcash Development Guidelines](https://zcash.readthedocs.io/en/latest/rtd_pages/development_guidelines.html).

---

## Workflow

1. Fork `zerocurrencycoin/Zero`, clone the fork, and add the project as `upstream`:

   ```bash
   git clone https://github.com/<you>/Zero.git
   cd Zero
   git remote add upstream https://github.com/zerocurrencycoin/Zero.git
   ```

2. Build per BUILD_ZERO "Build" and create a topic branch from `master`, which must always build and pass the merge gate.
3. Commit focused changes that each build and pass tests: an imperative subject of about 50 characters, a blank line, and a body wrapped at 72 characters stating what changed and why; no co-author or attribution trailers. A port from Zcash or Bitcoin Core names the upstream commit or pull request and stays close to its diff.
4. Run the merge gate, TEST_ZERO "Run". A bug fix includes a test that fails without it where practical.
5. Rebase on `upstream/master` and open a pull request on one topic, stating motivation and testing; refactoring, formatting, and behavior changes go in separate requests, and unfinished work is a draft. Consensus changes (block validity, subsidy, proof verification, network upgrades) need broader review and an activation plan.
6. Review uses the Bitcoin Core and Zcash terms: Concept ACK (goal agreed, code not reviewed), utACK (reviewed, not tested), Tested ACK (reviewed and tested), NACK (disagrees, with a reason). Address feedback with new commits and squash when asked; the merge follows once concerns are resolved and the gate passes.

---

## Coding

Code style and threading conventions follow the upstream Bitcoin Core and Zcash developer notes. Consensus and subsidy code is integer-only and must stay consistent across the miner, block validation, block templates, and RPC.

### Shell scripts

Scripts start with `#!/usr/bin/env bash` and must give the same result under bash 3.2 (macOS `/bin/bash`) and bash 5 (Linux; Homebrew on macOS, first on `PATH` when installed). `#!/bin/bash` always runs 3.2 on macOS. Constructs that differ:

- `~` or quotes in the replacement of `${var/pattern/replacement}`: bash 5 expands `~` to the home directory, and bash 3.2 keeps quotes and backslashes literally, so no spelling of `${VERSION/-/~}` works in both. Use `sed` or `tr`.
- Bash 4 features (`declare -A`, `mapfile`, `${var,,}`): absent in 3.2.

Check a script under both: `/bin/bash script.sh` and `/opt/homebrew/bin/bash script.sh` on macOS.

### Options and defaults

The code is the only source of `zerod` options and their defaults: `HelpMessage` in `src/init.cpp` prints each default from the constant the code uses, so a default changes in one place. A new or changed option needs its help line and an updated `doc/Options.csv` row (`contrib/tools/inventory-check.py --apply`) in the same change; `contrib/zero.conf` and `contrib/conf-templates/` are written by hand and show the help-text default, so a changed default is updated there too. The man pages are regenerated at the next version change (`contrib/devtools/gen-manpages.sh`).

### Development fee naming

Zero's 7.5% development fee runs on the founders-reward code inherited from Zcash. Zcash's founders reward is a different payment, so new text never calls Zero's fee a founders reward.

| Text | Name used |
|------|-----------|
| Documents, help text, log and error messages, comments in Zero-written code, Zero's Python test helpers (`dev_fee_share`, `REGTEST_DEV_FEE_START`) | "development fee" |
| C++ identifiers inherited from Zcash (`GetFoundersRewardAmount`, `vFoundersRewardAddress`, `GetLastFoundersRewardBlockHeight`, `txoutFounders`, `REGTEST_FOUNDERS_START`) | Unchanged: renaming touches consensus code and moves away from upstream |
| RPC field names and values, block reject reasons, listed in ZERO_COIN "Coinbase split" | Unchanged: pools and clients parse them |
| Upstream code and its comments, published release notes | Unchanged |

Text that names an unchanged identifier or field gives both once: "the development fee (`founders`)".

### Vendored subtrees

`src/leveldb`, `src/secp256k1`, and `src/univalue` match the upstream commits recorded by `git subtree` (`contrib/devtools/git-subtree-check.sh`), except for changes required to build or run, listed here. Code derived from Bitcoin Core and Zcash outside these subtrees keeps the upstream names and comments, so it compares and merges against upstream with small diffs.

| Subtree | File | Change | Reason |
|---------|------|--------|--------|
| `src/secp256k1` | `src/tests.c` | `shortkey` zero-initialized | GCC `-Wmaybe-uninitialized` on Ubuntu 24.04; upstream made the same change |

Upstream names that reach users: `AC_INIT` in `configure.ac` names the package `Zcash`, the tarname `zcash`, and the bug URL `https://github.com/zcash/zcash/issues`, which set `PACKAGE_NAME`, `PACKAGE_TARNAME`, `PACKAGE_BUGREPORT`, the `make dist` archive name, and the default `docdir`. `_COPYRIGHT_YEAR` is 2022: `LicenseInfo` in `src/util.cpp` prints the Bitcoin Core and Zcash copyright lines with no Zero line, and the man pages copy it; `COPYRIGHT_YEAR` and `COPYRIGHT_STR` in `src/clientversion.h` are the fallbacks for builds without the configure header. `PrivacyInfo` in `src/util.cpp`, the man pages, and README "Security Warnings" point to `https://z.cash/support/security/`. `doc/man/zcash-fetch-params.1` documents the script the archives ship as `zero-fetch-params`. The package, tarname, library, and header names (`libzcash`, `bitcoin-config.h`) and the upstream copyright lines stay; the license requires the upstream notices.

---

## Continuous integration

`.github/workflows/tests.yml` builds on Ubuntu 24.04 with `-j2` under a 240-minute timeout and runs `./contrib/run-tests.sh --strict` on pushes to `master`, `main`, and `develop` and on pull requests; pushes to a release branch such as `zero-410` do not start it, and `workflow_dispatch` needs the file on the default branch. `master` still has only `.github/workflows/Zero_Linux_CI.yml`, on `runs-on: ubuntu-18.04`, a retired runner image, so its jobs wait and are cancelled. `actions/checkout` needs glibc 2.28, so it cannot run in an `ubuntu:18.04` container.

---

## License

Contributions are licensed under the MIT license in [COPYING](COPYING).
