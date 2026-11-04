# BUILD_ZERO

Build and release `zerod`, `zero-cli`, and `zero-tx`.

---

## Scope

| Build host | Output | Tested |
|------------|--------|--------|
| Linux x86_64 | Linux binaries | Ubuntu 24.04, GCC 13.3 |
| macOS ARM64 | macOS binaries, macOS 15.0 and later | macOS 26.3, Apple Clang 21.0 |
| Linux x86_64 with MXE | Windows x86_64 binaries (`.exe`) | Cross-build only |

A Linux binary links the build host's glibc and libstdc++ and runs on that OS release or newer: glibc 2.39 on Ubuntu 24.04, 2.27 on 18.04. Windows builds have no ZMQ.

---

## Requirements

| Item | Requirement |
|------|-------------|
| Compiler | C++14: GCC 7 or later on Linux, Apple Clang on macOS, MXE mingw-w64 for Windows |
| Tools | GNU Make 4.0 or later, Git 2.0 or later, autotools, bash 4 or later for the scripts, 5 recommended (`zcutil/fmessage.sh` stops under bash 3) |
| Python | 3.10 or later, checked by `zcutil/check-setup.sh` and `contrib/run-tests.sh`; validated on 3.10.18 and 3.12 |
| Memory | 16 GB for parallel `make`; lower `-j` if the linker is killed |
| Disk | Under 6 GB for the tree, `depends/`, and objects |

Libraries come from `depends/` as pinned, hashed source archives, not from the system package manager.

---

## Build

Binaries are in `src/`. `fetch-params.sh` downloads `sapling-spend.params`, `sapling-output.params`, and `sprout-groth16.params` from `https://download.z.cash/downloads`, each as `<name>.part.1` and `<name>.part.2` joined (part 2 of the Sapling files is empty), checks SHA-256, keeps files of the expected size, and moves a wrong-size file to `<name>.bad` before fetching again. `ZC_LoadParams` (`src/init.cpp`) loads all three at every start.

### Linux

```bash
sudo apt install build-essential pkg-config libc6-dev m4 g++-multilib \
  autoconf libtool ncurses-dev unzip git python3 python3-zmq \
  zlib1g-dev wget bsdmainutils automake cmake curl
git clone https://github.com/zerocurrencycoin/Zero.git && cd Zero
./zcutil/fetch-params.sh
./zcutil/build.sh -j$(nproc)
```

Other distributions: install the same tools under their package names.

### macOS

```bash
brew install automake cmake pkg-config coreutils bash
./zcutil/fetch-params.sh
./zcutil/build.sh -j4
```

`sw_vers -productVersion` shows the macOS release; the `depends` host name carries the Darwin version from `uname -r` (for example `aarch64-apple-darwin25.3.0`). Darwin needs Boost built with `--toolset=clang` and `-Wno-enum-constexpr-conversion`, which `boost.mk` applies; `configure.ac` adds `-Wno-enum-constexpr-conversion` for the node when the compiler supports it, and `build.sh` exports `MACOSX_DEPLOYMENT_TARGET=15.0`; a manual `make` without it warns `ld: warning: -bind_at_load is deprecated`, which is harmless.

### Windows

Cross-build on the Linux host. Build MXE once (2 to 4 hours):

```bash
export MXE_ROOT=$HOME/mxe
sudo apt install -y autoconf automake autopoint bash bison bzip2 flex g++ g++-multilib gettext git gperf \
  intltool libc6-dev-i386 libgdk-pixbuf2.0-dev libltdl-dev libssl-dev libtool-bin libxml-parser-perl make \
  openssl p7zip-full patch perl pkg-config python3-mako python3-setuptools python3-tk python3-venv ruby sed \
  unzip wget xz-utils zstd
git clone https://github.com/mxe/mxe.git "$MXE_ROOT"
make -C "$MXE_ROOT" MXE_TARGETS='x86_64-w64-mingw32.static' gcc -j$(nproc)
```

Then build Zero; `-m PATH` applies only when `MXE_ROOT` is unset:

```bash
./zcutil/build.sh -win
```

---

## How the build works

The `zcutil` scripts; each lists its options with `--help`:

| Script | Does | Used in |
|--------|------|---------|
| `fetch-params.sh` | Downloads and checks the proving parameters | Build |
| `build.sh` | Runs `build-native.sh` on Linux and macOS, `build-win.sh` with `-win` | Build |
| `build-native.sh`, `build-win.sh` | Native build; Windows cross-build with MXE | Build |
| `check-setup.sh` | Checks the build host: toolchain and parameters; with `--win`, the MXE compiler under `MXE_ROOT` or on PATH, and Wine | Release |
| `check-release.sh` | Checks that tree, version, and build match a release tag | Release |
| `build-release.sh` | Runs `check-setup.sh`, `check-release.sh --levels=tree`, `build.sh`, then `check-release.sh` on the build: levels `tree,configure,build`, or `tree,configure` with `--win`, or the given `--levels` | Release |
| `release-linux.sh`, `release-macos.sh`, `release-win.sh` | Stage, sign, and archive the binaries of one platform | Release |
| `checksums.sh` | Writes `SHA256SUMS` lines for given archives or a directory (`artifacts/` by default), to a file or stdout; verifies them | Release |
| `fzero.sh`, `fmessage.sh` | Shared helpers and messages, sourced by the scripts above | -- |

`zcutil/build.sh` runs four stages every time:

| Stage | Command | Cost |
|-------|---------|------|
| depends | `make -C depends` | Seconds with a warm cache in `depends/built/$HOST/`; long on a cold cache, mostly Boost and the Rust crates |
| autogen | `./autogen.sh` | Seconds |
| configure | `./configure` with `CONFIG_SITE=depends/$HOST/share/config.site` | Under two minutes |
| make | `make -jN` | Minutes incremental, longer from clean |

`config.site` points the compilers, headers, libraries, and pkg-config at `depends/$HOST/`. A `./configure` without it uses system paths and fails with `libdb_cxx headers missing`, because Berkeley DB 6.2.32 comes only from `depends`; the same error means `depends` was not built for this `HOST` (check `ls depends/$HOST/include/db_cxx.h`).

After editing `src/` only, run `make -jN` in the configured tree. To run the stages by hand, as `build-native.sh` does:

```bash
HOST=$(./depends/config.guess)
make -C depends NO_PROTON=1 HOST="$HOST" -j$(nproc)
./autogen.sh
CONFIG_SITE=$PWD/depends/$HOST/share/config.site ./configure --prefix=$PWD/depends/$HOST --host="$HOST" CXXFLAGS='-g'
make -j$(nproc)
```

`depends/README.md` (variables such as `SOURCES_PATH` and `NO_WALLET`) and `depends/packages.md` (recipe format) are the upstream Bitcoin Core descriptions of `depends`. Keep `depends/built/` per clone: built packages record the absolute path of the clone that built them.

| Variable | Effect |
|----------|--------|
| `FZERO_MAX_JOBS` | Cap on the detected make jobs when no `-jN` is given (default 8, `zcutil/fzero.sh`) |
| `CONFIGURE_FLAGS` | Extra `./configure` options; not `CXXFLAGS`, which `build-native.sh` sets to `-g` after them |
| `RUST_USE_SYSTEM=1`, `FORCE_DEPENDS_RUST=1` | `RUST_USE_SYSTEM=1`: system `cargo` and `rustc` on Linux; macOS uses the system Rust by default; otherwise, and on every host with `FORCE_DEPENDS_RUST=1`, `depends` uses the pinned Rust 1.32.0 (`depends/packages/rust.mk`). Check which one a build used: `depends/$HOST/native/bin/rustc --version` (a symlink to the system `rustc` when system Rust is used) |

Versions are pinned in `depends/packages/*.mk`: Berkeley DB 6.2.32 sets the wallet file format and fixes the ARM64 mutex crashes of 6.2.23; OpenSSL 1.1.1w (end of life upstream); libsodium 1.0.21; libevent 2.1.12; Googletest 1.16.0, the last release for C++14; librustzcash changes only with protocol work.

`depends` compiles with `-O1`, as in zcashd; `build-native.sh` adds `-g`.

### Build problems

| Symptom | Fix |
|---------|-----|
| `virtual memory exhausted`, or the compiler is killed | Lower the job count (`-j2`) or add swap |
| `search path '<old path>/depends/...' not found` | The clone was moved or `depends/built/` was copied from another clone: clean rebuild |
| Anything else after a recipe or host change | Clean rebuild |

Clean rebuild (`depends` has no `clean` target; `depends/sources/` can stay):

```bash
make distclean
rm -rf depends/$HOST depends/built/$HOST depends/work
./zcutil/build.sh
```

---

## Release

Every step runs at the release commit on the release branch, with `git status --short` empty before each tag.

**Version.** `_CLIENT_VERSION_*` in `configure.ac`, edited by hand. `_CLIENT_VERSION_BUILD` 0 to 24 gives `-betaN` (N = build + 1), 25 to 49 `-rcN` (N = build - 24), 50 the release, above 50 `-N` (N = build - 50). `_CLIENT_VERSION_IS_RELEASE` stays `true` for candidates, so they skip the pre-release warning. The fallback 8.8.8.8 in `src/clientversion.h` is intentional. After a change, rebuild and run `./contrib/devtools/gen-manpages.sh`. `check-release.sh` decodes the defines; its `--release` default is a fixed version (`grep -n '^RELEASE=' zcutil/check-release.sh`), so pass `--release` on every run.

**Names.** Release branch `zero-XYZ` for X.Y.Z (`zero-410`). Annotated tags carry the version the build reports: `vX.Y.Z`, before it `vX.Y.Z-betaN` and `vX.Y.Z-rcN`. Names from before v4.1.0 stay.

**Release constants.** Unchanged since earlier releases:

- Checkpoint: mainnet `checkpointData` (`src/chainparams.cpp`) ends at height 700,000. Below it `ConnectBlock` skips script checks and `ContextualCheckBlockHeader` refuses forks, both off with `-checkpoints=0`; `GuessVerificationProgress` extrapolates sync progress from its transaction count and daily rate. `IsInitialBlockDownload` holds while the tip has less work than `consensus.nMinimumChainWork`, from the same release.
- Deprecation: `APPROX_RELEASE_HEIGHT` 1,385,000 plus `WEEKS_UNTIL_DEPRECATION` 520 (`src/deprecation.h`) gives height 4,005,800. `EnforceNodeDeprecation`, mainnet only, warns 20,160 blocks before through the log, `-alertnotify`, and the metrics screen, and stops the node at the height, with no override. `signrawtransaction` uses `APPROX_RELEASE_HEIGHT` as the least height for the consensus branch ID.

**Test.** `./zcutil/check-setup.sh`, build, then TEST_ZERO "Release bar" on each platform.

**Tag.** `check-release.sh` must print READY on every line:

```bash
./zcutil/check-release.sh --release vX.Y.Z-rcN --expect HEAD --levels=tree,configure,build
git tag -a vX.Y.Z-rcN -m "Zero vX.Y.Z-rcN"
./zcutil/check-release.sh --release vX.Y.Z-rcN --exact --levels=tree,configure,build
git push origin <release branch> vX.Y.Z-rcN
```

**Package.** At the tag on each build host. Each script stages the binaries and README in `bin/`, strips them unless `-s`, takes the version from the build unless `-v`, writes the archive to `artifacts/`, and rewrites `artifacts/SHA256SUMS` over every file there.

| Run on | Command | Output |
|--------|---------|--------|
| Linux, after `build.sh` | `./zcutil/release-linux.sh` | `linux-zero-v<ver>.tgz`, `linux-zero-v<ver>.deb` |
| macOS, after `build.sh` | `./zcutil/release-macos.sh --sign IDENTITY --notarize PROFILE` | `macos-zero-v<ver>-<arch>.zip` |
| Linux, after `build.sh -win` | `./zcutil/release-win.sh --sign-pkcs12 FILE` | `win-zero-v<ver>.zip` |

Linux and macOS archives include `zcutil/fetch-params.sh` as `zero-fetch-params`. `--sign` applies a Developer ID signature with the hardened runtime; `--notarize` submits the zip to `xcrun notarytool`, and Gatekeeper checks it online, since a zip of command-line tools cannot be stapled. `--sign-pkcs12` applies Authenticode with `osslsigncode`, password in `ZERO_AUTHENTICODE_PASS`. Without them the archives are unsigned, and the scripts warn.

The `.deb` has `Package: zero`, `Version:` the release version, `Architecture:` the host's, and `Depends: libc6 (>= 2.27)`. Check it before release:

```bash
dpkg-deb -f artifacts/linux-zero-v<ver>.deb Version Depends Architecture
dpkg-deb -c artifacts/linux-zero-v<ver>.deb
```

`release-win.sh` starts the zipped binaries under Wine (`sudo apt install -y wine`) in a temporary prefix and datadir and fails unless `zerod.exe -version` reports the version, a regtest start reaches "Done loading", `zero-cli.exe getblockchaininfo` answers, and `stop` ends with "Shutdown: done", in under 30 s. Without Wine, pass `--no-smoke` to `release-win.sh` and `--no-wine` to `check-setup.sh --win` or `build-release.sh --win`, and start `zerod.exe` from the zip on Windows.

**Checksum.** After the last signing step, write one `SHA256SUMS` over the final archives of the release and of a release published with it, such as Zerowallet's: `./zcutil/checksums.sh FILE...` writes `SHA256SUMS` in the current directory, one line per file with its bare name, and `-o -` prints the lines so a script can append them (`checksums.sh -o - FILE... >> SHA256SUMS`). Put `SHA256SUMS` beside the archives and check it with `./zcutil/checksums.sh --verify SHA256SUMS`, then attach the same file to each release; users verify with `--ignore-missing` (README "Install"). `artifacts/SHA256SUMS`, rewritten by each `release-*.sh` over every file in `artifacts/`, is not published. `SHA256SUMS` is unsigned until a method is decided; CI artifacts are not releases.

**Publish.** On the GitHub Releases page of the repository: draft a new release on the existing tag `vX.Y.Z`, title `Zero vX.Y.Z`, body from `doc/release-notes/release-notes-X.Y.Z.md` (changes against the previous published release), and attach the release's archives and `SHA256SUMS`; then publish.

**Master.** After publishing, fast-forward `master` to the release branch:

```bash
git checkout master
git merge --ff-only <release branch>
git push origin master
```

Downloads are verified and installed per README "Install".
