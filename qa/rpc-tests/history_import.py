#!/usr/bin/env python3
# Copyright 2026 Zero Developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php.

"""
Wallet history while blocks import.

During -reindex, -loadblock, or a bootstrap.dat import, the block index and the
transaction index are incomplete, so archived transactions read as not found and the
history RPCs return a partial list. getalldata and the zs_* history RPCs refuse with
-28 ("Importing blocks") until the import ends; afterwards the history matches the one
before the import.

The 725-block cache gives the wallet a few hundred coinbase entries. -checkblockindex=1
makes each connected block walk the index, which slows the reindex enough to poll it.
"""

import time

from test_framework.test_framework import BitcoinTestFramework
from test_framework.authproxy import JSONRPCException
from test_framework.util import assert_equal, start_node, stop_node, wait_bitcoinds


class HistoryImportTest(BitcoinTestFramework):

    def setup_network(self):
        self.nodes = [start_node(0, self.options.tmpdir)]
        self.is_network_split = False

    def call_history(self, node):
        """Call each history RPC once; return the names that refused with -28."""
        refused = []
        for name, call in (("zs_listtransactions", lambda: node.zs_listtransactions()),
                           ("getalldata", lambda: node.getalldata(0))):
            try:
                call()
            except JSONRPCException as e:
                assert_equal(e.error["code"], -28)
                assert "Importing blocks" in e.error["message"], e.error["message"]
                refused.append(name)
        return refused

    def run_test(self):
        node = self.nodes[0]
        tip = node.getblockcount()
        before = node.zs_listtransactions()
        assert len(before) > 0

        stop_node(node, 0)
        wait_bitcoinds()
        node = self.nodes[0] = start_node(0, self.options.tmpdir, ["-reindex", "-checkblockindex=1"])

        refusals = {"zs_listtransactions": 0, "getalldata": 0}
        deadline = time.time() + 300
        while node.getblockcount() < tip and time.time() < deadline:
            for name in self.call_history(node):
                refusals[name] += 1
            time.sleep(0.05)
        print("refusals during the import: %s" % refusals)
        assert refusals["zs_listtransactions"] > 0, "no refusal seen during the import"
        assert refusals["getalldata"] > 0, "no refusal seen during the import"

        # The import flag clears just after the tip is reached.
        after = None
        for _ in range(200):
            try:
                after = node.zs_listtransactions()
                break
            except JSONRPCException as e:
                assert_equal(e.error["code"], -28)
                time.sleep(0.1)
        assert after is not None, "history still refused after the import"
        assert_equal(sorted(x["txid"] for x in after), sorted(x["txid"] for x in before))
        assert all(x["confirmations"] > 0 for x in after), "unconfirmed entries after the import"
        node.getalldata(0)


if __name__ == '__main__':
    HistoryImportTest().main()
