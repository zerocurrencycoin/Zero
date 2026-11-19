#!/usr/bin/env python3
# Copyright 2026 Zero Developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php.

"""
-regtesthalving: the regtest subsidy halving interval.

With interval 20 the subsidy is 10 ZER below height 20, 5 from 20, 2.5 from 40;
getblocksubsidy and the coinbase outputs follow it, and the schedule holds across a
restart with the same value. The framework's subsidy helpers take the interval.
Invalid values and use off regtest are refused at startup (checked by hand: the test
framework starts regtest nodes only).

Tests that need a 10,000 ZER collateral build their chain with a larger interval;
regtest's default 150 caps total emission near 3,000 ZER.
"""

from decimal import Decimal

from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, initialize_chain_clean, start_node, \
    stop_node, wait_bitcoinds, miner_share

INTERVAL = 20


class RegtestHalvingTest(BitcoinTestFramework):

    def setup_chain(self):
        initialize_chain_clean(self.options.tmpdir, 1)

    def setup_network(self):
        self.nodes = [start_node(0, self.options.tmpdir, ["-regtesthalving=%d" % INTERVAL])]
        self.is_network_split = False

    def coinbase_value(self, height):
        node = self.nodes[0]
        return Decimal(node.getblock(node.getblockhash(height), 2)['tx'][0]['vout'][0]['value'])

    def run_test(self):
        node = self.nodes[0]
        node.generate(45)

        for height, expected in ((19, "10"), (20, "5"), (39, "5"), (40, "2.5"), (45, "2.5")):
            assert_equal(Decimal(node.getblocksubsidy(height)['miner']), Decimal(expected))
            assert_equal(miner_share(height, INTERVAL), Decimal(expected))
        for height in (1, 19, 20, 25, 40, 45):
            assert_equal(self.coinbase_value(height), miner_share(height, INTERVAL))

        # A restart with the same value keeps the chain valid and the schedule.
        stop_node(node, 0)
        wait_bitcoinds()
        node = self.nodes[0] = start_node(0, self.options.tmpdir, ["-regtesthalving=%d" % INTERVAL])
        assert_equal(node.getblockcount(), 45)
        node.generate(1)
        assert_equal(self.coinbase_value(46), miner_share(46, INTERVAL))


if __name__ == '__main__':
    RegtestHalvingTest().main()
