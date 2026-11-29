#!/usr/bin/env python3
"""Adapt pinned upstream host tests to PKG-Store's explicit game menu and clean socket ownership."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

catalog = root / "tests/test_catalog.cpp"
source = catalog.read_text(encoding="utf-8").replace("\r\n", "\n")
catalog_pattern = re.compile(
    r"(?m)^(?P<indent>[ \t]*)g\.action\(CONFIRM\);\n"
    r"(?P=indent)g\.action\(CONFIRM\);\n"
    r"(?P=indent)g\.action\(DOWN\);\n"
    r"(?P=indent)g\.action\(CONFIRM\);\n"
    r"(?P=indent)assert\(g\.detail && g\.variantSelected == 0 && !g\.canDownloadVersion\(\)\);"
)
catalog_replacement = """\g<indent>g.action(CONFIRM);
\g<indent>assert(g.gameActionMenu && !g.detail);
\g<indent>g.action(DOWN); // Details follows Start / download when no completed job exists.
\g<indent>g.action(CONFIRM);
\g<indent>assert(g.detail && g.variantSelected == 0 && !g.canDownloadVersion());"""
source, count = catalog_pattern.subn(catalog_replacement, source, count=1)
if count != 1:
    raise SystemExit(f"Expected one catalogue game-menu navigation sequence to update, found {count}")
catalog.write_text(source, encoding="utf-8", newline="\n")

swarm = root / "tests/test_torrent_swarm.py"
source = swarm.read_text(encoding="utf-8").replace("\r\n", "\n")
swarm_pattern = re.compile(
    r"(?m)^(?P<indent>[ \t]*)s = socket\.create_connection\(\('127\.0\.0\.1', port\), timeout=40\)\n"
    r"(?P=indent)s\.sendall\(b'\\x13BitTorrent protocol' \+ b'\\x00' \* 8 \+ IHASH \+ os\.urandom\(20\)\)\n"
    r"(?P=indent)hs = exact\(s, 68\)\n"
    r"(?P=indent)if hs\[28:48\] == IHASH: serve_pieces\(s, \{\}, stats\)"
)
swarm_replacement = """\g<indent>with socket.create_connection(('127.0.0.1', port), timeout=40) as s:
\g<indent>    s.sendall(b'\\x13BitTorrent protocol' + b'\\x00' * 8 + IHASH + os.urandom(20))
\g<indent>    hs = exact(s, 68)
\g<indent>    if hs[28:48] == IHASH: serve_pieces(s, {}, stats)"""
source, count = swarm_pattern.subn(swarm_replacement, source, count=1)
if count != 1:
    raise SystemExit(f"Expected one incoming-peer socket lifecycle to update, found {count}")
swarm.write_text(source, encoding="utf-8", newline="\n")
print("Updated upstream game-menu regression and closed incoming-peer test socket.")
