#!/usr/bin/env python3
# Copyright (c) 2016 The Zcash developers
# Copyright 2026 Zero Developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php.

"""
Invalid-chain warning.

A chain that failed validation and has more than 6 blocks of work above the tip sets the
warning "We do not appear to fully agree with our peers!" in getinfo `errors` and
getnetworkinfo `warnings`, and logs "Found invalid chain at least ~6 blocks longer than
our best chain". Invalidating 100 blocks makes the invalidated branch that chain. The
warning stays while it is longer, and clears once the active chain has more work.

-alertnotify runs only in builds with ENABLE_SYSTEM_COMMAND and is not checked here.
The large-work valid-fork warning was removed (Bitcoin Core #19905); nothing sets it.
"""

import os

from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, start_node

WARNING = "We do not appear to fully agree with our peers!"


class HardForkDetectionTest(BitcoinTestFramework):

    def setup_network(self):
        self.nodes = [start_node(0, self.options.tmpdir)]
        self.is_network_split = False

    def warnings(self):
        node = self.nodes[0]
        return node.getinfo()["errors"], node.getnetworkinfo()["warnings"]

    def debug_log(self):
        with open(os.path.join(self.options.tmpdir, "node0", "regtest", "debug.log"), encoding="utf-8", errors="replace") as f:
            return f.read()

    def run_test(self):
        node = self.nodes[0]
        assert_equal(self.warnings(), ("", ""))

        node.generate(100)
        top = node.getblockcount()
        # Invalidate from the top down so each call disconnects one block.
        for height in range(top, top - 100, -1):
            node.invalidateblock(node.getblockhash(height))

        errors, warnings = self.warnings()
        assert WARNING in errors, errors
        assert WARNING in warnings, warnings
        assert "Found invalid chain at least ~6 blocks longer than our best chain" in self.debug_log()

        # Still shorter than the invalid branch: the warning stays.
        node.generate(50)
        assert WARNING in self.warnings()[1]

        # Longer than the invalid branch: the warning clears.
        node.generate(60)
        assert_equal(self.warnings(), ("", ""))


if __name__ == '__main__':
    HardForkDetectionTest().main()
