#!/usr/bin/env python3
"""Add HTTPS tracker fallbacks so PS4 swarms are not UDP-only."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
p = root / "src/torrent.c"
s = p.read_text(encoding="utf-8")

old = 'static const char*defaults[]={"udp://tracker.opentrackr.org:1337/announce","udp://open.stealth.si:80/announce","udp://tracker.torrent.eu.org:451/announce","udp://exodus.desync.com:6969/announce","udp://open.demonii.com:1337/announce"};'
new = 'static const char*defaults[]={"udp://tracker.opentrackr.org:1337/announce","udp://open.stealth.si:80/announce","udp://tracker.torrent.eu.org:451/announce","udp://exodus.desync.com:6969/announce","udp://open.demonii.com:1337/announce","https://tracker.tamersunion.org:443/announce","https://tracker.opentrackr.org:443/announce"};'
if old not in s:
    raise SystemExit("Missing tracker defaults anchor")
s = s.replace(old, new, 1)

old = 'if(ok)LOG("Tracker %s: %u peers (seeders %d, leechers %d), next announce in %ds",tr->host,peers,tr->seeders,tr->leechers,(int)((tr->next-now)/1000));'
new = 'if(ok)LOG("Tracker %s (%s): %u peers listed (seeders %d, leechers %d), next announce in %ds",tr->host,tr->udp?"UDP":"HTTP(S)",peers,tr->seeders,tr->leechers,(int)((tr->next-now)/1000));'
if old not in s:
    raise SystemExit("Missing tracker success log anchor")
s = s.replace(old, new, 1)
old = 'else LOG("Tracker %s: FAILED (%s); retry %d in %ds",tr->host,why,tr->fails,(int)((tr->next-now)/1000));'
new = 'else LOG("Tracker %s (%s): FAILED (%s); retry %d in %ds",tr->host,tr->udp?"UDP":"HTTP(S)",why,tr->fails,(int)((tr->next-now)/1000));'
if old not in s:
    raise SystemExit("Missing tracker failure log anchor")
s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8", newline="\n")
print("Added two HTTPS tracker fallbacks and explicit transport diagnostics.")
