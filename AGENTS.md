# Agent Instructions - Zero Knowledge Zcash clone Zero

**Files:** No removal, destructive overwrite, or new fileswithout explicit user directive or confirmation.
**Git:** No `Co-authored-by:` or attribution trailers.
**Shell:** Run commands and scripts with bash (`bash -c` and `#!/usr/bin/env bash`), not zsh.
**Code Comments:** Avoid excessive boilerplate, trivial and punctuation-heavy function headers, and low-information parameter labels; strive for tight, descriptive, and intuitive naming instead. Use inline comments to document tricky implementation details and special considerations. No tracking IDs, commit hashes, release or tag codes, PR and issue numbers, fix history and change trajectory, dates, links, and similar externally tracked or largely transient information in code, scripts, help text, or comments, unless it is expected to remain persistent and is truly needed to communicate a major reference, like a CVE. Do not replicate content of a commit message, design document, or release note. Code vendored or ported from another project keeps its layout, text, and comments.
**Decisions:** A proposal remains proposed until the developer decides it; it is not an implementation step. Postponed items retain all details needed to resume.
**Existing Directions and Scripts:** Read existing build, release, and test steps and scripts before creating or proposing new ones from scratch. For CLI commands give one command per line and no comments. Do not launch commands that may take more than several minutes without notice, direction, and confirmation. Do not launch multiple parallel or concurrent commands without an assessment or estimate of system memory, storage, and cores.
**Documents:** One main central location per subject, point, fact: merge updates into existing sections, delete copies, and remove moved content from its source. No parentheticals or punctuation in headings and section titles. Cite code by file and function, not line number. Use ASCII only including formatting (`--`, `->`, `"`, `...`).
**Map:** Document list and links only in the documentation map, preferably in README.md.  A cross-document references used sparingly and name a specific subsection by title. References used strictly for specific content, not general topic coverage. Group topics by subject and order sections for clarity and without redundancy.

## Zero full node zerod

**Start:** README.md. Directory repo only contains Zero full node zerod; Zerowallet is a separate repository.
**Daemon output:** Redirect `zerod -daemon` output to a file; a pipe or captured output blocks until the node stops.
**Vendored subtrees:** `src/leveldb`, `src/secp256k1`, `src/univalue` stay identical to upstream except changes required to build or run. Record each change in CONTRIBUTING.md "Vendored subtrees".
**Ports:** A mainnet `zerod` ofter runs P2P host on IP port 23801 and RPC 23811; test configurations use other ports.
