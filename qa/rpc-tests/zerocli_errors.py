#!/usr/bin/env python3
# Copyright 2026 Zero Developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php.

"""
zero-cli error reporting.

- HTTP 401: the message names the credentials used (rpcuser and rpcpassword from the
  command line or the conf file).
- An HTTP error with a text body, such as 503 "Work queue depth exceeded" from a full
  work queue: the message shows the body after the status. A local stub server answers
  503 so the case does not depend on timing.
Both exit with status 1.
"""

import http.server
import os
import subprocess
import threading

from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, start_node, rpc_port


class Stub503(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = b"Work queue depth exceeded"
        self.send_response(503)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class ZeroCliErrorsTest(BitcoinTestFramework):

    def setup_network(self):
        self.nodes = [start_node(0, self.options.tmpdir)]
        self.is_network_split = False

    def cli(self, *args):
        datadir = os.path.join(self.options.tmpdir, "node0")
        proc = subprocess.run(["zero-cli", "-regtest", "-datadir=" + datadir] + list(args),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
        return proc.returncode, proc.stderr.strip()

    def run_test(self):
        # Working credentials from the conf file.
        code, err = self.cli("-rpcport=%d" % rpc_port(0), "getblockcount")
        assert_equal((code, err), (0, ""))

        # Wrong password: the source of the credentials is named.
        code, err = self.cli("-rpcport=%d" % rpc_port(0), "-rpcpassword=wrong", "getblockcount")
        assert_equal(code, 1)
        assert "incorrect rpcuser or rpcpassword" in err, err
        assert "credentials used: rpcuser and rpcpassword from the command line or" in err, err
        assert "zero.conf" in err, err

        # HTTP 503 with a text body: the body follows the status.
        server = http.server.HTTPServer(("127.0.0.1", 0), Stub503)
        thread = threading.Thread(target=server.handle_request)
        thread.start()
        code, err = self.cli("-rpcconnect=127.0.0.1", "-rpcport=%d" % server.server_address[1], "getblockcount")
        thread.join(30)
        server.server_close()
        assert_equal(code, 1)
        assert_equal(err, "error: server returned HTTP error 503: Work queue depth exceeded")


if __name__ == '__main__':
    ZeroCliErrorsTest().main()
