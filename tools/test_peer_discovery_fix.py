#!/usr/bin/env python3
"""Regression tests for PS4 BitTorrent peer discovery patch."""
import unittest
from peer_discovery_fix import transform


BASE = """static const char*defaults[]={"udp://tracker.opentrackr.org:1337/announce","udp://open.stealth.si:80/announce","udp://tracker.torrent.eu.org:451/announce","udp://exodus.desync.com:6969/announce","udp://open.demonii.com:1337/announce"};
ih,pi,port?port:6881,(unsigned long long)up
if(!lp)lp=6881;req[96]=lp>>8;req[97]=lp&255;
if(ok)LOG("Tracker %s: %u peers (seeders %d, leechers %d), next announce in %ds",tr->host,peers,tr->seeders,tr->leechers,(int)((tr->next-now)/1000));
else LOG("Tracker %s: FAILED (%s); retry %d in %ds",tr->host,why,tr->fails,(int)((tr->next-now)/1000));
"""


class PeerDiscoveryTests(unittest.TestCase):
    def test_adds_multiple_live_udp_and_http_tracker_fallbacks(self):
        result = transform(BASE)
        for tracker in (
            "udp://tracker.qu.ax:6969/announce",
            "udp://tracker-udp.gbitt.info:80/announce",
            "udp://tracker.dler.org:6969/announce",
            "http://open.tracker.cl:1337/announce",
            "http://tracker.renfei.net:8080/announce",
            "https://tracker.opentrackr.org:443/announce",
        ):
            self.assertIn(tracker, result)

    def test_does_not_claim_to_listen_on_port_6881_when_listener_is_off(self):
        result = transform(BASE)
        self.assertIn("ih,pi,port,(unsigned long long)up", result)
        self.assertIn("req[96]=lp>>8;req[97]=lp&255;", result)
        self.assertNotIn("port?port:6881", result)
        self.assertNotIn("if(!lp)lp=6881", result)

    def test_logs_tracker_transport_for_failures_and_successes(self):
        result = transform(BASE)
        self.assertIn('tr->udp?"UDP":"HTTP(S)"', result)
        self.assertIn("peers listed", result)
        self.assertIn("FAILED (%s)", result)

    def test_fails_closed_if_upstream_source_changes(self):
        with self.assertRaises(SystemExit):
            transform("int main() { return 0; }")


if __name__ == "__main__":
    unittest.main()
