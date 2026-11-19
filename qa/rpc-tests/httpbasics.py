#!/usr/bin/env python3
# Copyright (c) 2014 The Bitcoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or https://www.opensource.org/licenses/mit-license.php .

#
# Test rpc http basics
#

from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, start_nodes

import base64

import http.client as httplib
import urllib.parse as urlparse

class HTTPBasicsTest (BitcoinTestFramework):
    def setup_nodes(self):
        return start_nodes(4, self.options.tmpdir)

    def run_test(self):

        #################################################
        # lowlevel check for http persistent connection #
        #################################################
        url = urlparse.urlparse(self.nodes[0].url)
        authpair = (url.username + ':' + url.password).encode('utf-8')
        headers = {"Authorization": "Basic " + base64.b64encode(authpair).decode('ascii')}

        conn = httplib.HTTPConnection(url.hostname, url.port)
        conn.connect()
        conn.request('POST', '/', '{"method": "getbestblockhash"}', headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)
        assert_equal(conn.sock!=None, True) # according to http/1.1 connection must still be open!

        # send 2nd request without closing connection
        conn.request('POST', '/', '{"method": "getchaintips"}', headers)
        out2 = conn.getresponse().read()
        assert_equal(b'"error":null' in out2, True) # must also response with a correct json-rpc message
        assert_equal(conn.sock!=None, True) # according to http/1.1 connection must still be open!
        conn.close()

        # same should be if we add keep-alive because this should be the std. behaviour
        headers = {"Authorization": "Basic " + base64.b64encode(authpair).decode('ascii'), "Connection": "keep-alive"}

        conn = httplib.HTTPConnection(url.hostname, url.port)
        conn.connect()
        conn.request('POST', '/', '{"method": "getbestblockhash"}', headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)
        assert_equal(conn.sock!=None, True) # according to http/1.1 connection must still be open!

        # send 2nd request without closing connection
        conn.request('POST', '/', '{"method": "getchaintips"}', headers)
        out2 = conn.getresponse().read()
        assert_equal(b'"error":null' in out2, True) # must also response with a correct json-rpc message
        assert_equal(conn.sock!=None, True) # according to http/1.1 connection must still be open!
        conn.close()

        # now do the same with "Connection: close"
        headers = {"Authorization": "Basic " + base64.b64encode(authpair).decode('ascii'), "Connection":"close"}

        conn = httplib.HTTPConnection(url.hostname, url.port)
        conn.connect()
        conn.request('POST', '/', '{"method": "getbestblockhash"}', headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)
        assert_equal(conn.sock!=None, False) # now the connection must be closed after the response

        # node1 (2nd node) is running with disabled keep-alive option
        urlNode1 = urlparse.urlparse(self.nodes[1].url)
        authpair = (urlNode1.username + ':' + urlNode1.password).encode('utf-8')
        headers = {"Authorization": "Basic " + base64.b64encode(authpair).decode('ascii')}

        conn = httplib.HTTPConnection(urlNode1.hostname, urlNode1.port)
        conn.connect()
        conn.request('POST', '/', '{"method": "getbestblockhash"}', headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)

        # node2 (third node) is running with standard keep-alive parameters which means keep-alive is on
        urlNode2 = urlparse.urlparse(self.nodes[2].url)
        authpair = (urlNode2.username + ':' + urlNode2.password).encode('utf-8')
        headers = {"Authorization": "Basic " + base64.b64encode(authpair).decode('ascii')}

        conn = httplib.HTTPConnection(urlNode2.hostname, urlNode2.port)
        conn.connect()
        conn.request('POST', '/', '{"method": "getbestblockhash"}', headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)
        assert_equal(conn.sock!=None, True) # connection must be closed because bitcoind should use keep-alive by default

        # Request line plus headers are limited to 8,192 bytes (MAX_HEADERS_SIZE, as zcashd and
        # Bitcoin Core): a 10,000-byte path is refused with HTTP 400, as in Bitcoin Core's interface_http.py.
        conn = httplib.HTTPConnection(urlNode2.hostname, urlNode2.port)
        conn.connect()
        conn.request('GET', '/' + ('x' * 10000), '', headers)
        out1 = conn.getresponse()
        assert_equal(out1.status, httplib.BAD_REQUEST)

        # Headers well under the limit are served.
        conn = httplib.HTTPConnection(urlNode2.hostname, urlNode2.port)
        conn.connect()
        long_headers = dict(headers)
        long_headers["X-Padding"] = "y" * 6000
        conn.request('POST', '/', '{"method": "getbestblockhash"}', long_headers)
        out1 = conn.getresponse().read()
        assert_equal(b'"error":null' in out1, True)

if __name__ == '__main__':
    HTTPBasicsTest().main()
