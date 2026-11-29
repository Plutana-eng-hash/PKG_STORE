#!/usr/bin/env python3
"""Improve public swarm discovery and report the real PS4 listen port."""
from pathlib import Path
import sys


def replace_once(source, old, new, label):
    if old not in source:
        raise SystemExit("Missing peer discovery patch anchor: " + label)
    return source.replace(old, new, 1)


def transform(source):
    old = 'static const char*defaults[]={"udp://tracker.opentrackr.org:1337/announce","udp://open.stealth.si:80/announce","udp://tracker.torrent.eu.org:451/announce","udp://exodus.desync.com:6969/announce","udp://open.demonii.com:1337/announce"};'
    new = 'static const char*defaults[]={"udp://tracker.opentrackr.org:1337/announce","udp://open.stealth.si:80/announce","udp://tracker.torrent.eu.org:451/announce","udp://exodus.desync.com:6969/announce","udp://open.demonii.com:1337/announce","udp://tracker.qu.ax:6969/announce","udp://tracker-udp.gbitt.info:80/announce","udp://tracker.bittor.pw:1337/announce","udp://tracker.corpscorp.online:80/announce","udp://tracker.dler.org:6969/announce","http://open.tracker.cl:1337/announce","http://tracker.dler.com:6969/announce","udp://tracker2.dler.org:80/announce","udp://tracker.ducks.party:1984/announce","udp://explodie.org:6969/announce","http://tracker.renfei.net:8080/announce","udp://tracker.gmi.gd:6969/announce","udp://tracker.t-rb.org:6969/announce","udp://tracker.ixuexi.click:6969/announce","udp://tracker.edkj.club:6969/announce","https://tracker.tamersunion.org:443/announce","https://tracker.opentrackr.org:443/announce"};'
    source = replace_once(source, old, new, "default tracker list")

    old = 'ih,pi,port?port:6881,(unsigned long long)up'
    source = replace_once(source, old, 'ih,pi,port,(unsigned long long)up', "HTTP tracker listen port")

    old = 'if(!lp)lp=6881;req[96]=lp>>8;req[97]=lp&255;'
    source = replace_once(source, old, 'req[96]=lp>>8;req[97]=lp&255;', "UDP tracker listen port")

    old = 'if(ok)LOG("Tracker %s: %u peers (seeders %d, leechers %d), next announce in %ds",tr->host,peers,tr->seeders,tr->leechers,(int)((tr->next-now)/1000));'
    new = 'if(ok)LOG("Tracker %s (%s): %u peers listed (seeders %d, leechers %d), next announce in %ds",tr->host,tr->udp?"UDP":"HTTP(S)",peers,tr->seeders,tr->leechers,(int)((tr->next-now)/1000));'
    source = replace_once(source, old, new, "tracker success transport diagnostics")

    old = 'else LOG("Tracker %s: FAILED (%s); retry %d in %ds",tr->host,why,tr->fails,(int)((tr->next-now)/1000));'
    new = 'else LOG("Tracker %s (%s): FAILED (%s); retry %d in %ds",tr->host,tr->udp?"UDP":"HTTP(S)",why,tr->fails,(int)((tr->next-now)/1000));'
    source = replace_once(source, old, new, "tracker failure transport diagnostics")
    return source


def main():
    root = Path(sys.argv[1]).resolve()
    path = root / "src/torrent.c"
    path.write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print("Added a refreshed public tracker pool, accurate listen-port announcements, and transport-specific diagnostics.")


if __name__ == "__main__":
    main()
