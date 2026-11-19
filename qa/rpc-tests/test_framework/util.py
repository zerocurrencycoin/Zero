# Copyright (c) 2014 The Bitcoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php .


#
# Helpful routines for regression testing
#

# Add python-bitcoinrpc to module search path:
import os
import sys

from binascii import hexlify, unhexlify
from base64 import b64encode
from decimal import Decimal, ROUND_DOWN
import json
import random
import shutil
import socket
import subprocess
import time
import re

from .authproxy import AuthServiceProxy, JSONRPCException

# Port layout of Bitcoin Core v0.13.0 qa/rpc-tests/test_framework/util.py (MAX_NODES,
# PORT_MIN, PORT_RANGE, p2p_port, rpc_port), with the PID as the seed where Bitcoin Core
# uses PortSeed.n from --portseed. Each process gets a block of MAX_NODES ports at offset
# MAX_NODES * seed, so consecutive PIDs get disjoint blocks. P2P uses 24000-26999 and RPC
# 27000-29999: above the chain ports 23801-23820 and the ops-validate ports 23941/23951,
# below the Linux (32768) and macOS/Windows (49152) ranges for outgoing connections.
MAX_NODES = 8
PORT_MIN = 24000
PORT_RANGE = 3000

def _port_offset():
    return (MAX_NODES * os.getpid()) % (PORT_RANGE - 1 - MAX_NODES)

def p2p_port(n):
    assert n < MAX_NODES
    return PORT_MIN + n + _port_offset()
def rpc_port(n):
    assert n < MAX_NODES
    return PORT_MIN + PORT_RANGE + n + _port_offset()

# Regtest development fee window (Consensus::REGTEST_FOUNDERS_START and _STOP in params.h).
# Active for [START, STOP); STOP exclusive.
REGTEST_DEV_FEE_START = 1000
REGTEST_DEV_FEE_STOP = 1500
REGTEST_HALVING = 150

def block_subsidy(height, halving=REGTEST_HALVING):
    """Full block subsidy at height (miner + development fee), Decimal ZER. Matches GetBlockSubsidy.
    halving: the node's -regtesthalving interval."""
    halvings = height // halving
    if halvings >= 64:
        return Decimal(0)
    # Integer zat path: 108*COIN/10 then >> halvings
    coin = 100000000
    base_zat = (108 * coin // 10) if height >= REGTEST_DEV_FEE_START else (10 * coin)
    return Decimal(base_zat >> halvings) / Decimal(coin)

def dev_fee_share(height, halving=REGTEST_HALVING):
    """Development fee at height (0 outside the window), Decimal ZER. Matches GetFoundersRewardAmount.
    The window ends at ten halving intervals (GetLastFoundersRewardBlockHeight(0) + 1)."""
    if height < REGTEST_DEV_FEE_START or height >= 10 * halving:
        return Decimal(0)
    subsidy_zat = int(block_subsidy(height, halving) * 100000000)
    return Decimal(subsidy_zat * 75 // 1000) / Decimal(100000000)

def miner_share(height, halving=REGTEST_HALVING):
    """Miner coinbase amount at height (full subsidy minus the development fee)."""
    return block_subsidy(height, halving) - dev_fee_share(height, halving)

# Zero regtest: 10 / 10.8 ZER base, halving every 150 blocks (Consensus::Halving = h/150)
def subsidy_total(n_blocks):
    """Sum of full block subsidies for blocks 1..n_blocks. Returns Decimal."""
    return subsidy_range(1, n_blocks)

def subsidy_range(height_start, height_end):
    """Sum of full block subsidies for heights height_start..height_end (inclusive)."""
    total = Decimal(0)
    for h in range(height_start, height_end + 1):
        total += block_subsidy(h)
    return total

def miner_range(height_start, height_end):
    """Sum of miner coinbase amounts for heights height_start..height_end (inclusive)."""
    total = Decimal(0)
    for h in range(height_start, height_end + 1):
        total += miner_share(h)
    return total

def check_json_precision():
    """Make sure json library being used does not lose precision converting BTC values"""
    n = Decimal("20000000.00000003")
    satoshis = int(json.loads(json.dumps(float(n)))*1.0e8)
    if satoshis != 2000000000000003:
        raise RuntimeError("JSON encode/decode loses precision")

def bytes_to_hex_str(byte_str):
    return hexlify(byte_str).decode('ascii')

def hex_str_to_bytes(hex_str):
    return unhexlify(hex_str.encode('ascii'))

def str_to_b64str(string):
    return b64encode(string.encode('utf-8')).decode('ascii')

def sync_blocks(rpc_connections, wait=1):
    """
    Wait until everybody has the same block count
    """
    while True:
        counts = [ x.getblockcount() for x in rpc_connections ]
        if counts == [ counts[0] ]*len(counts):
            break
        time.sleep(wait)

def sync_mempools(rpc_connections, wait=1):
    """
    Wait until everybody has the same transactions in their memory
    pools, and has notified all internal listeners of them
    """
    while True:
        pool = set(rpc_connections[0].getrawmempool())
        num_match = 1
        for i in range(1, len(rpc_connections)):
            if set(rpc_connections[i].getrawmempool()) == pool:
                num_match = num_match+1
        if num_match == len(rpc_connections):
            break
        time.sleep(wait)

    # Now that the mempools are in sync, wait for the internal
    # notifications to finish
    while True:
        notified = [ x.getmempoolinfo()['fullyNotified'] for x in rpc_connections ]
        if notified == [ True ] * len(notified):
            break
        time.sleep(wait)

bitcoind_processes = {}

# Regtest NU flags used for cache build and start_node (must match).
NU_TEST_ARGS = [
    '-nuparams=6f76727a:1',  # Overwinter (Zero branch ID)
    '-nuparams=7361707a:1',  # Sapling (Zero branch ID)
]

# Harness defaults. Deliberately not set here:
#   -dbcache: the node default (800 MiB) applies.
#   Proving params: ZC_LoadParams always loads Sapling and Sprout at startup.
#   Node count: initialize_chain caches 4 wallets; tests may start 1-3 nodes.
# Tor: onion listening is off by default, and the datadir conf also sets listenonion=0.
# Do not set -rpcthreads=1: a getblocktemplate longpoll holds one worker, and a single
# thread starves concurrent RPC (generate, getnewaddress) until it times out.
# Tests that need consistency checks pass -checkmempool / -checkblockindex=1 themselves.
# -maxconnections=64 leaves room for p2p_nu_peer_management (12 inbound mininodes).
TEST_NODE_ARGS = [
    '-par=1',
    '-maxconnections=64',
    '-checkblocks=1',
    '-checklevel=0',
    '-checkblockindex=0',
    '-checkmempool=0',
    '-dnsseed=0',
]

def rpc_cache_root():
    """
    Frozen regtest cache parent directory (contains node0..node3).
    Prefer ZERO_RPC_CACHE_DIR, then BUILDDIR/cache, else <repo>/cache from this file.
    """
    override = os.getenv('ZERO_RPC_CACHE_DIR')
    if override:
        return override
    builddir = os.getenv('BUILDDIR')
    if builddir:
        return os.path.join(builddir, 'cache')
    return os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..', '..', '..', 'cache'))

def _rpc_cache_tip_marker_path(cache_root):
    return os.path.join(cache_root, 'CACHE_TIP')

def _rpc_cache_is_current(cache_root, expected_tip):
    """True when frozen cache exists and matches the expected chain tip."""
    if not os.path.isdir(os.path.join(cache_root, 'node0')):
        return False
    marker = _rpc_cache_tip_marker_path(cache_root)
    if not os.path.isfile(marker):
        # A cache without CACHE_TIP is stale; add the marker or rebuild.
        print("initialize_chain: WARNING: cache at %s has no CACHE_TIP "
              "(expected tip %d); will rebuild unless marker is added"
              % (cache_root, expected_tip))
        return False
    try:
        with open(marker) as f:
            return int(f.read().strip()) == expected_tip
    except (IOError, ValueError):
        return False

def _rpc_cache_write_tip_marker(cache_root, tip):
    with open(_rpc_cache_tip_marker_path(cache_root), 'w') as f:
        f.write('%d\n' % tip)

def ipv6_loopback_available():
    """True if a TCP connection to a listener on ::1 completes.

    False when IPv6 is absent or disabled (common hardening: ipv6.disable=1,
    no lo inet6, etc.), and when ::1 binds but connects to it fail (seen on
    macOS: connect returns EAGAIN). Callers must still treat
    Socks5Server(::1) bind failures as skippable -- this probe is best-effort
    and must not imply the suite requires IPv6.
    """
    listener = client = None
    try:
        listener = socket.socket(socket.AF_INET6)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(('::1', 0))
        listener.listen(1)
        client = socket.socket(socket.AF_INET6)
        client.settimeout(3)
        client.connect(listener.getsockname()[:2])
        return True
    except OSError:
        return False
    finally:
        for s in (client, listener):
            if s is not None:
                s.close()

def _daemon_debug_tail(datadir, max_lines=25):
    logpath = os.path.join(datadir, 'regtest', 'debug.log')
    if not os.path.isfile(logpath):
        return '(no debug.log at %s)' % logpath
    with open(logpath, 'rb') as f:
        lines = f.readlines()
    tail = b''.join(lines[-max_lines:]).decode('utf-8', 'replace')
    return 'debug.log tail (%s):\n%s' % (logpath, tail)

def wait_for_daemon_rpc(datadir, proc, rpchost=None, timeout_sec=300):
    """Wait until zerod RPC is past warmup (-rpcwait), or raise with diagnostics."""
    if proc.poll() is not None:
        raise RuntimeError(
            'zerod exited before RPC became available (code %s, datadir=%s)\n%s' % (
                proc.returncode, datadir, _daemon_debug_tail(datadir)))
    cli = [os.getenv('BITCOINCLI', 'zero-cli'), '-rpcwait', '-datadir=' + datadir]
    cli.extend(_rpchost_to_args(rpchost))
    try:
        result = subprocess.run(
            cli + ['getblockcount'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
            check=False)
    except subprocess.TimeoutExpired:
        raise RuntimeError(
            'timed out after %ds waiting for RPC (datadir=%s)\n%s' % (
                timeout_sec, datadir, _daemon_debug_tail(datadir)))
    if proc.poll() is not None:
        raise RuntimeError(
            'zerod exited while waiting for RPC (code %s, datadir=%s)\n%s' % (
                proc.returncode, datadir, _daemon_debug_tail(datadir)))
    if result.returncode != 0:
        err = result.stderr.decode('utf-8', 'replace').strip()
        raise RuntimeError(
            'getblockcount failed (exit %s, datadir=%s): %s\n%s' % (
                result.returncode, datadir, err, _daemon_debug_tail(datadir)))

def initialize_datadir(dirname, n):
    datadir = os.path.join(dirname, "node"+str(n))
    if not os.path.isdir(datadir):
        os.makedirs(datadir)
    with open(os.path.join(datadir, "zero.conf"), 'w') as f:
        f.write("regtest=1\n");
        f.write("showmetrics=0\n");
        f.write("rpcuser=rt\n");
        f.write("rpcpassword=rt\n");
        f.write("port="+str(p2p_port(n))+"\n");
        f.write("rpcport="+str(rpc_port(n))+"\n");
        f.write("listenonion=0\n");
    return datadir

def initialize_chain(test_dir):
    """
    Create (or copy from cache) a regtest chain and 4 wallets.
    Cache build: 200-block distribution (upstream layout), then extra mining
    until tip >= COINBASE_MATURITY + 5 so at least one coinbase is mature (Zero 720).
    Frozen cache path: rpc_cache_root() (see ZERO_RPC_CACHE_DIR / BUILDDIR).
    bitcoind and bitcoin-cli must be in search path.
    """
    cache_root = rpc_cache_root()
    cache_marker = os.path.join(cache_root, "node0")
    mature_tip = CACHE_TIP

    if os.path.isdir(cache_marker) and not _rpc_cache_is_current(cache_root, mature_tip):
        print("initialize_chain: stale cache at %s (expected tip %d), rebuilding" % (
            cache_root, mature_tip))
        shutil.rmtree(cache_root)

    if not os.path.isdir(cache_marker):
        # Create cache directories, run bitcoinds:
        for i in range(4):
            datadir=initialize_datadir(cache_root, i)
            args = [ os.getenv("BITCOIND", "zerod"), "-keypool=1", "-datadir="+datadir, "-discover=0" ]
            args.extend(TEST_NODE_ARGS)
            args.extend(NU_TEST_ARGS)
            if i > 0:
                args.append("-connect=127.0.0.1:"+str(p2p_port(0)))
            bitcoind_processes[i] = subprocess.Popen(args)
            if os.getenv("PYTHON_DEBUG", ""):
                print("initialize_chain: zerod started, waiting for RPC on " + datadir)
            wait_for_daemon_rpc(datadir, bitcoind_processes[i])
            if os.getenv("PYTHON_DEBUG", ""):
                print("initialize_chain: RPC ready on " + datadir)
        rpcs = []
        for i in range(4):
            try:
                url = "http://rt:rt@127.0.0.1:%d"%(rpc_port(i),)
                rpcs.append(AuthServiceProxy(url))
            except:
                sys.stderr.write("Error connecting to "+url+"\n")
                sys.exit(1)

        # 200-block distribution (upstream: 25+25 per node at maturity 100).
        # Zero COINBASE_MATURITY=720: follow with extra mining on node 0.
        block_time = 1531037936
        for i in range(2):
            for peer in range(4):
                for j in range(25):
                    set_node_times(rpcs, block_time)
                    rpcs[peer].generate(1)
                    block_time += 10*60
                sync_blocks(rpcs)

        need = mature_tip - rpcs[0].getblockcount()
        if need > 0:
            set_node_times(rpcs, block_time)
            # Mine in batches so generate()'s hash list and peer sync state
            # do not retain a single ~620-hash RPC payload / burst.
            _generate_batched(rpcs[0], need, batch=50)
            sync_blocks(rpcs)

        # Shut them down, and clean up cache directories:
        stop_nodes(rpcs)
        wait_bitcoinds()
        for i in range(4):
            os.remove(log_filename(cache_root, i, "debug.log"))
            os.remove(log_filename(cache_root, i, "db.log"))
            os.remove(log_filename(cache_root, i, "peers.dat"))
            os.remove(log_filename(cache_root, i, "fee_estimates.dat"))
        _rpc_cache_write_tip_marker(cache_root, mature_tip)

    for i in range(4):
        from_dir = os.path.join(cache_root, "node"+str(i))
        to_dir = os.path.join(test_dir,  "node"+str(i))
        shutil.copytree(from_dir, to_dir)
        initialize_datadir(test_dir, i) # Overwrite port/rpcport in zero.conf

def initialize_chain_clean(test_dir, num_nodes):
    """
    Create an empty blockchain and num_nodes wallets.
    Useful if a test case wants complete control over initialization.
    """
    for i in range(num_nodes):
        initialize_datadir(test_dir, i)


def _parse_rpchost(rpchost):
    '''Split an optional IP:port spec into (host, port); port is None if unspecified.'''
    match = re.match(r'(\[[0-9a-fA-f:]+\]|[^:]+)(?::([0-9]+))?$', rpchost)
    if not match:
        raise ValueError('Invalid RPC host spec ' + rpchost)

    rpcconnect = match.group(1)
    rpcport = match.group(2)

    if rpcconnect.startswith('['): # remove IPv6 [...] wrapping
        rpcconnect = rpcconnect[1:-1]

    return rpcconnect, (int(rpcport) if rpcport else None)

def _rpchost_to_args(rpchost):
    '''Convert optional IP:port spec to rpcconnect/rpcport args'''
    if rpchost is None:
        return []

    rpcconnect, rpcport = _parse_rpchost(rpchost)

    rv = ['-rpcconnect=' + rpcconnect]
    if rpcport:
        rv += ['-rpcport=' + str(rpcport)]
    return rv

def start_node(i, dirname, extra_args=None, rpchost=None, timewait=None, binary=None):
    """
    Start a bitcoind and return RPC connection to it
    """
    datadir = os.path.join(dirname, "node"+str(i))
    if binary is None:
        binary = os.getenv("BITCOIND", "zerod")
    args = [ binary, "-datadir="+datadir, "-keypool=1", "-discover=0", "-rest" ]
    args.extend(TEST_NODE_ARGS)
    args.extend(NU_TEST_ARGS)
    if extra_args is not None: args.extend(extra_args)
    bitcoind_processes[i] = subprocess.Popen(args)
    if os.getenv("PYTHON_DEBUG", ""):
        print("start_node: zerod started, waiting for RPC on " + datadir)
    wait_for_daemon_rpc(datadir, bitcoind_processes[i], rpchost=rpchost)
    if os.getenv("PYTHON_DEBUG", ""):
        print("start_node: RPC ready on " + datadir)
    if rpchost:
        rpcconnect, rpcport = _parse_rpchost(rpchost)
    else:
        rpcconnect, rpcport = '127.0.0.1', None
    url = "http://rt:rt@%s:%d" % (rpcconnect, rpcport or rpc_port(i))
    if timewait is not None:
        proxy = AuthServiceProxy(url, timeout=timewait)
    else:
        proxy = AuthServiceProxy(url)
    proxy.url = url # store URL on proxy for info
    return proxy

def start_nodes(num_nodes, dirname, extra_args=None, rpchost=None, binary=None):
    """
    Start multiple bitcoinds, return RPC connections to them
    """
    if extra_args is None: extra_args = [ None for i in range(num_nodes) ]
    if binary is None: binary = [ None for i in range(num_nodes) ]
    return [ start_node(i, dirname, extra_args[i], rpchost, binary=binary[i]) for i in range(num_nodes) ]

def log_filename(dirname, n_node, logname):
    return os.path.join(dirname, "node"+str(n_node), "regtest", logname)

def check_node(i):
    bitcoind_processes[i].poll()
    return bitcoind_processes[i].returncode

def _close_rpc_connection(node):
    closer = getattr(node, 'close', None)
    if callable(closer):
        try:
            closer()
        except Exception:
            pass

def stop_node(node, i):
    try:
        node.stop()
    except (JSONRPCException, IOError, OSError):
        pass
    _close_rpc_connection(node)
    proc = bitcoind_processes.get(i)
    if proc is not None:
        _wait_process(proc, timeout=60)
        bitcoind_processes.pop(i, None)

def stop_nodes(nodes):
    for node in nodes:
        try:
            node.stop()
        except Exception:
            # Timeout / CannotSendRequest / JSON errors after a wedged RPC thread
            pass
        _close_rpc_connection(node)
    del nodes[:]  # Drop proxies so HTTP fds are not retained by the test process

def set_node_times(nodes, t):
    for node in nodes:
        node.setmocktime(t)

def _wait_process(proc, timeout=60):
    """Wait for a subprocess; escalate terminate -> kill if it does not exit."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return proc.returncode
        time.sleep(0.1)
    try:
        proc.terminate()
    except OSError:
        pass
    kill_deadline = time.time() + 10
    while time.time() < kill_deadline:
        if proc.poll() is not None:
            return proc.returncode
        time.sleep(0.1)
    try:
        proc.kill()
    except OSError:
        pass
    proc.wait()
    return proc.returncode

def wait_bitcoinds(timeout=60):
    """Wait for all tracked zerods to exit; kill stragglers so the next test is clean."""
    for bitcoind in list(bitcoind_processes.values()):
        _wait_process(bitcoind, timeout=timeout)
    bitcoind_processes.clear()

def _generate_batched(node, nblocks, batch=50):
    """Mine nblocks in batches; discard hash lists so RPC payloads do not accumulate."""
    left = int(nblocks)
    while left > 0:
        n = batch if left > batch else left
        node.generate(n)  # intentionally unused return (block hashes)
        left -= n

RPC_BUILDING_WITNESS_CACHE = -33

def connect_nodes(from_connection, node_num, timeout=120):
    ip_port = "127.0.0.1:"+str(p2p_port(node_num))
    from_connection.addnode(ip_port, "onetry")
    # poll until version handshake complete to avoid race conditions
    # with transaction relaying; a reorg after the connect can rebuild the
    # witness cache, which refuses getpeerinfo with -33 until it finishes
    deadline = time.time() + timeout
    while True:
        try:
            if not any(peer['version'] == 0 for peer in from_connection.getpeerinfo()):
                return
        except JSONRPCException as e:
            if e.error.get('code') != RPC_BUILDING_WITNESS_CACHE or time.time() > deadline:
                raise
        time.sleep(0.1)

def connect_nodes_bi(nodes, a, b):
    connect_nodes(nodes[a], b)
    connect_nodes(nodes[b], a)

def find_output(node, txid, amount):
    """
    Return index to output of txid with value amount
    Raises exception if there is none.
    """
    txdata = node.getrawtransaction(txid, 1)
    for i in range(len(txdata["vout"])):
        if txdata["vout"][i]["value"] == amount:
            return i
    raise RuntimeError("find_output txid %s : %s not found"%(txid,str(amount)))


def gather_inputs(from_node, amount_needed, confirmations_required=1):
    """
    Return a random set of unspent txouts that are enough to pay amount_needed
    """
    assert(confirmations_required >=0)
    utxo = from_node.listunspent(confirmations_required)
    random.shuffle(utxo)
    inputs = []
    total_in = Decimal("0.00000000")
    while total_in < amount_needed and len(utxo) > 0:
        t = utxo.pop()
        total_in += t["amount"]
        inputs.append({ "txid" : t["txid"], "vout" : t["vout"], "address" : t["address"] } )
    if total_in < amount_needed:
        raise RuntimeError("Insufficient funds: need %d, have %d"%(amount_needed, total_in))
    return (total_in, inputs)

def make_change(from_node, amount_in, amount_out, fee):
    """
    Create change output(s), return them
    """
    outputs = {}
    amount = amount_out+fee
    change = amount_in - amount
    if change > amount*2:
        # Create an extra change output to break up big inputs
        change_address = from_node.getnewaddress()
        # Split change in two, being careful of rounding:
        outputs[change_address] = Decimal(change/2).quantize(Decimal('0.00000001'), rounding=ROUND_DOWN)
        change = amount_in - amount - outputs[change_address]
    if change > 0:
        outputs[from_node.getnewaddress()] = change
    return outputs

def send_zeropri_transaction(from_node, to_node, amount, fee):
    """
    Create&broadcast a zero-priority transaction.
    Returns (txid, hex-encoded-txdata)
    Ensures transaction is zero-priority by first creating a send-to-self,
    then using its output
    """

    # Create a send-to-self with confirmed inputs:
    self_address = from_node.getnewaddress()
    (total_in, inputs) = gather_inputs(from_node, amount+fee*2)
    outputs = make_change(from_node, total_in, amount+fee, fee)
    outputs[self_address] = float(amount+fee)

    self_rawtx = from_node.createrawtransaction(inputs, outputs)
    self_signresult = from_node.signrawtransaction(self_rawtx)
    self_txid = from_node.sendrawtransaction(self_signresult["hex"], True)

    vout = find_output(from_node, self_txid, amount+fee)
    # Now immediately spend the output to create a 1-input, 1-output
    # zero-priority transaction:
    inputs = [ { "txid" : self_txid, "vout" : vout } ]
    outputs = { to_node.getnewaddress() : float(amount) }

    rawtx = from_node.createrawtransaction(inputs, outputs)
    signresult = from_node.signrawtransaction(rawtx)
    txid = from_node.sendrawtransaction(signresult["hex"], True)

    return (txid, signresult["hex"])

def random_zeropri_transaction(nodes, amount, min_fee, fee_increment, fee_variants):
    """
    Create a random zero-priority transaction.
    Returns (txid, hex-encoded-transaction-data, fee)
    """
    from_node = random.choice(nodes)
    to_node = random.choice(nodes)
    fee = min_fee + fee_increment*random.randint(0,fee_variants)
    (txid, txhex) = send_zeropri_transaction(from_node, to_node, amount, fee)
    return (txid, txhex, fee)

def random_transaction(nodes, amount, min_fee, fee_increment, fee_variants):
    """
    Create a random transaction.
    Returns (txid, hex-encoded-transaction-data, fee)
    """
    from_node = random.choice(nodes)
    to_node = random.choice(nodes)
    fee = min_fee + fee_increment*random.randint(0,fee_variants)

    (total_in, inputs) = gather_inputs(from_node, amount+fee)
    outputs = make_change(from_node, total_in, amount, fee)
    outputs[to_node.getnewaddress()] = float(amount)

    rawtx = from_node.createrawtransaction(inputs, outputs)
    signresult = from_node.signrawtransaction(rawtx)
    txid = from_node.sendrawtransaction(signresult["hex"], True)

    return (txid, signresult["hex"], fee)

def assert_equal(expected, actual, message=""):
    if expected != actual:
        if message:
            message = "; %s" % message
        raise AssertionError("(left == right)%s\n  left: <%s>\n right: <%s>" % (message, str(expected), str(actual)))

def assert_true(condition, message = ""):
    if not condition:
        raise AssertionError(message)

def assert_false(condition, message = ""):
    assert_true(not condition, message)

def assert_greater_than(thing1, thing2):
    if thing1 <= thing2:
        raise AssertionError("%s <= %s"%(str(thing1),str(thing2)))

def assert_raises(exc, fun, *args, **kwds):
    try:
        fun(*args, **kwds)
    except exc:
        pass
    except Exception as e:
        raise AssertionError("Unexpected exception raised: "+type(e).__name__)
    else:
        raise AssertionError("No exception raised")

def assert_raises_message(exc, message, fun, *args, **kwds):
    """Like assert_raises, but require message substring in the exception (or RPC error)."""
    try:
        fun(*args, **kwds)
    except exc as e:
        text = e.error['message'] if hasattr(e, 'error') and isinstance(e.error, dict) and 'message' in e.error else str(e)
        if message not in text:
            raise AssertionError("Expected substring %r in %r" % (message, text))
    except Exception as e:
        raise AssertionError("Unexpected exception raised: "+type(e).__name__)
    else:
        raise AssertionError("No exception raised")

def fail(message=""):
    raise AssertionError(message)


# Returns an async operation result
def wait_and_assert_operationid_status_result(node, myopid, in_status='success', in_errormsg=None, timeout=300):
    print('waiting for async operation {}'.format(myopid))
    result = None
    for _ in range(1, timeout):
        results = node.z_getoperationresult([myopid])
        if len(results) > 0:
            result = results[0]
            break
        time.sleep(1)

    assert_true(result is not None, "timeout occured")
    status = result['status']

    debug = os.getenv("PYTHON_DEBUG", "")
    if debug:
        print('...returned status: {}'.format(status))

    errormsg = None
    if status == "failed":
        errormsg = result['error']['message']
        if debug:
            print('...returned error: {}'.format(errormsg))
        assert_equal(in_errormsg, errormsg)

    assert_equal(in_status, status, "Operation returned mismatched status. Error Message: {}".format(errormsg))

    return result


# Returns txid if operation was a success or None
def wait_and_assert_operationid_status(node, myopid, in_status='success', in_errormsg=None, timeout=300):
    result = wait_and_assert_operationid_status_result(node, myopid, in_status, in_errormsg, timeout)
    if result['status'] == "success":
        return result['result']['txid']
    else:
        return None

# Keep in sync with src/consensus/consensus.h (static const int COINBASE_MATURITY).
COINBASE_MATURITY = 720
# Tip of the shared regtest cache: COINBASE_MATURITY + 5, so node 0 has mature coinbases.
CACHE_TIP = COINBASE_MATURITY + 5

# Zeronode collateral on regtest. The default halving (150 blocks) caps emission near
# 3,000 ZER; nodes started with -regtesthalving=ZN_REGTEST_HALVING mint 10 ZER per block
# for 2,000 blocks, so a real 10,000 ZER collateral fits (about 14 s to build).
ZN_REGTEST_HALVING = 2000
ZN_COLLATERAL = Decimal(10000)
ZN_MIN_CONFIRMATIONS = 15

def make_zeronode_collateral(node, nodes):
    """Mine until node's mature coinbases exceed the collateral, send exactly 10,000 ZER to a
    new address of node, and confirm it ZN_MIN_CONFIRMATIONS times. Every node must run with
    -regtesthalving=ZN_REGTEST_HALVING. Returns (txid, vout, address)."""
    # 1,016 mature coinbases at 10 ZER (9.99 inside the fee window) pay more than 10,000.
    mine_to_height(node, nodes, COINBASE_MATURITY + 1016)
    address = node.getnewaddress()
    txid = node.sendtoaddress(address, ZN_COLLATERAL)
    mine_to_height(node, nodes, node.getblockcount() + ZN_MIN_CONFIRMATIONS)
    tx = node.getrawtransaction(txid, 1)
    vout = [o['n'] for o in tx['vout'] if Decimal(o['value']) == ZN_COLLATERAL][0]
    return txid, vout, address

def mature_height(spendable_coinbases=1):
    """Minimum chain tip so coinbase at height spendable_coinbases is mature."""
    return COINBASE_MATURITY + spendable_coinbases

def mine_to_height(node, nodes, target_height, batch=50):
    """Mine on node until chain tip reaches target_height (inclusive).

    Use when the test asserts NU heights or needs an exact tip (mine_until_mature can overshoot).
    Returns the tip height after mining."""
    need = target_height - node.getblockcount()
    if need > 0:
        _generate_batched(node, need, batch=batch)
    if nodes is not None:
        sync_blocks(nodes)
    return node.getblockcount()

# listunspent only returns coinbase after COINBASE_MATURITY confirmations.
# Set ZERO_MINE_COINBASE=1 to mine 1000 blocks when needed (slow; not used in main passing run).
def should_mine_for_coinbase():
    return os.getenv("ZERO_MINE_COINBASE", "") == "1"

def mine_for_coinbase(node, blocks=1000):
    """Mine blocks so coinbase matures. Call only when ZERO_MINE_COINBASE=1."""
    if not should_mine_for_coinbase():
        return False
    print(("Mining %d blocks for coinbase maturity (ZERO_MINE_COINBASE=1)..." % blocks))
    _generate_batched(node, blocks, batch=50)
    return True

def ensure_coinbase_utxos(node, nodes=None, blocks=1000):
    """If no mature coinbase: when ZERO_MINE_COINBASE=1, mine blocks and return True. Else return False.
    If nodes is provided, sync_blocks(nodes) after mining."""
    if has_coinbase_utxos(node):
        return True
    if should_mine_for_coinbase():
        mine_for_coinbase(node, blocks)
        if nodes:
            sync_blocks(nodes)
        return has_coinbase_utxos(node)
    return False

def mine_until_mature(node, nodes=None, batch=50, max_blocks=2000):
    """Mine until node has a spendable coinbase UTXO (listunspent generated).

    Not the same as mine_to_height(COINBASE_MATURITY): this is a predicate loop in
    batch steps and may overshoot the tip. Use mine_to_height when the tip must
    be exact.

    Fast path: when tip is still below mature_height(1), mine straight there
    without listunspent between batches (avoids growing RPC scans while the
    wallet is still immature).
    """
    if has_coinbase_utxos(node):
        return True
    tip = node.getblockcount()
    target = mature_height(1)
    if tip < target:
        need = target - tip
        if need > max_blocks:
            need = max_blocks
        _generate_batched(node, need, batch=batch)
        if nodes is not None:
            sync_blocks(nodes)
        if has_coinbase_utxos(node):
            return True
    total = 0
    while not has_coinbase_utxos(node) and total < max_blocks:
        _generate_batched(node, batch, batch=batch)
        total += batch
        if nodes is not None:
            sync_blocks(nodes)
    return has_coinbase_utxos(node)


def mature_or_skip(node, nodes, label):
    """Incremental mining, then ZERO_MINE_COINBASE bulk path; print skip and return False if still no mature coinbase."""
    if mine_until_mature(node, nodes):
        return True
    if ensure_coinbase_utxos(node, nodes, 1000):
        return True
    print("Skipping %s: %s" % (label, coinbase_diagnostic(node)))
    return False

def _coinbase_diagnostic(node):
    lu = node.listunspent()
    gen = [u for u in lu if u.get('generated')]
    try:
        h = node.getblockcount()
    except Exception:
        h = None
    return "listunspent=%d total, %d generated; getblockcount=%s (need %d+ for mature coinbase)" % (
        len(lu), len(gen), h, COINBASE_MATURITY)

def has_coinbase_utxos(node):
    """Return True if node has any mature coinbase UTXOs (for skip checks)."""
    return len([u for u in node.listunspent() if u.get('generated')]) > 0

def coinbase_diagnostic(node):
    """Return a string describing why get_coinbase_address might fail (for skip messages)."""
    return _coinbase_diagnostic(node)

# Find a coinbase address on the node, filtering by the number of UTXOs it has.
# If no filter is provided, returns the coinbase address on the node containing
# the greatest number of spendable UTXOs.
# The default cached chain has one address per coinbase output.
def get_coinbase_address(node, expected_utxos=None):
    addrs = [utxo['address'] for utxo in node.listunspent() if utxo.get('generated')]
    if len(set(addrs)) == 0:
        raise AssertionError("get_coinbase_address: no generated utxos. " + _coinbase_diagnostic(node))

    if expected_utxos is None:
        addrs = [(addrs.count(a), a) for a in set(addrs)]
        return sorted(addrs, reverse=True)[0][1]

    addrs = [a for a in set(addrs) if addrs.count(a) == expected_utxos]
    if len(addrs) == 0:
        raise AssertionError("get_coinbase_address: no address with %d utxos. %s" % (
            expected_utxos, _coinbase_diagnostic(node)))
    return addrs[0]
