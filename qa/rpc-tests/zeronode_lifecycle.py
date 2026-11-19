#!/usr/bin/env python3
# Copyright 2026 Zero Developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php.

"""
Zeronode lifecycle on regtest with a real 10,000 ZER collateral.

Both nodes run with -regtesthalving=2000, so regtest can mint the collateral
(make_zeronode_collateral). Node 0 holds the collateral and runs the zeronode; node 1 is
a peer that only watches the list.

1. zeronode.conf locks the collateral at startup (-znconflock, default on).
2. startalias announces the zeronode; node 1 lists its collateral outpoint.
3. A restart keeps the collateral locked.
4. Spending the collateral makes node 1 drop the entry at its next list check, which runs
   every 60 seconds (CheckAndRemove in the obfuscation thread).

Fast regtest mining puts block times minutes ahead of the clock, and a peer rejects a
broadcast signed before the block that gave the collateral its 15th confirmation. Both
nodes therefore run on mock time just after the tip; it steps forward while waiting for
the list check, which rechecks an entry only after 5 seconds of node time.

Payments with the payment sporks on are not covered: regtest sporks need a spork key the
framework does not hold.
"""

import os
import time
from decimal import Decimal

from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import (
    assert_equal,
    connect_nodes_bi,
    initialize_chain_clean,
    make_zeronode_collateral,
    p2p_port,
    start_node,
    start_nodes,
    stop_node,
    set_node_times,
    sync_blocks,
    ZN_REGTEST_HALVING,
)

BASE_ARGS = ['-debug=zeronode', '-txindex=1', '-regtesthalving=%d' % ZN_REGTEST_HALVING]
SYNC_TIMEOUT = 180
LIST_TIMEOUT = 150


def wait_until(predicate, timeout, what):
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(1)
    raise AssertionError('timed out waiting for ' + what)


def zn_synced(node):
    return node.znsync('status').get('RequestedZeronodeAssets') == 999


def listed(node, txid, vout):
    for entry in node.listzeronodes():
        if entry.get('txhash') == txid and int(entry.get('outidx', -1)) == vout:
            return entry
    return None


def locked(node, txid, vout):
    return any(o['txid'] == txid and o['vout'] == vout for o in node.listlockunspent())


class ZeronodeLifecycleTest(BitcoinTestFramework):

    def setup_chain(self):
        print("Initializing test directory " + self.options.tmpdir)
        initialize_chain_clean(self.options.tmpdir, 2)

    def setup_network(self, split=False):
        self.nodes = start_nodes(2, self.options.tmpdir, [BASE_ARGS, BASE_ARGS])
        connect_nodes_bi(self.nodes, 0, 1)
        self.is_network_split = False
        self.sync_all()

    def restart_zeronode(self, privkey):
        stop_node(self.nodes[0], 0)
        args = BASE_ARGS + ['-zeronode=1', '-zeronodeprivkey=' + privkey,
                            '-zeronodeaddr=127.0.0.1:%d' % p2p_port(0), '-mocktime=%d' % self.mocktime]
        self.nodes[0] = start_node(0, self.options.tmpdir, extra_args=args)
        connect_nodes_bi(self.nodes, 0, 1)
        sync_blocks(self.nodes)
        return self.nodes[0]

    def run_test(self):
        node, peer = self.nodes
        txid, vout, _ = make_zeronode_collateral(node, self.nodes)
        self.mocktime = node.getblock(node.getbestblockhash())['time'] + 60
        set_node_times(self.nodes, self.mocktime)
        assert {'txhash': txid, 'outputidx': vout} in node.getzeronodeoutputs()

        privkey = node.createzeronodekey()
        conf_path = os.path.join(self.options.tmpdir, 'node0', 'regtest', 'zeronode.conf')
        with open(conf_path, 'w') as f:
            f.write('zn1 127.0.0.1:%d %s %s %d\n' % (p2p_port(0), privkey, txid, vout))

        # 1. zeronode.conf locks the collateral at startup.
        node = self.restart_zeronode(privkey)
        assert locked(node, txid, vout), node.listlockunspent()

        # 2. startalias, then the peer lists the zeronode.
        wait_until(lambda: zn_synced(node) and zn_synced(peer), SYNC_TIMEOUT, 'znsync')
        result = node.startalias('zn1')
        print('startalias: %s' % result)
        entry = wait_until(lambda: listed(peer, txid, vout), LIST_TIMEOUT, 'the peer to list the zeronode')
        print('peer lists: %s' % entry)
        assert listed(node, txid, vout)

        # 3. A restart keeps the collateral locked.
        node = self.restart_zeronode(privkey)
        assert locked(node, txid, vout), node.listlockunspent()

        # 4. Spend the collateral; the peer drops the entry at its next list check.
        node.lockunspent(True, [{'txid': txid, 'vout': vout}])
        dest = node.getnewaddress()
        raw = node.createrawtransaction([{'txid': txid, 'vout': vout}], {dest: Decimal('9999.999')})
        signed = node.signrawtransaction(raw)
        assert signed['complete'], signed
        node.sendrawtransaction(signed['hex'])
        node.generate(1)
        sync_blocks(self.nodes)
        def dropped():
            self.mocktime += 10
            set_node_times(self.nodes, self.mocktime)
            return listed(peer, txid, vout) is None
        wait_until(dropped, LIST_TIMEOUT, 'the peer to drop the zeronode')


if __name__ == '__main__':
    ZeronodeLifecycleTest().main()
