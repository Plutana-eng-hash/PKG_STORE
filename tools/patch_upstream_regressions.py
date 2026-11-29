#!/usr/bin/env python3
"""Adapt pinned upstream host tests to PKG-Store's explicit game menu and clean socket ownership."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

catalog = root / "tests/test_catalog.cpp"
source = catalog.read_text(encoding="utf-8")
old = """        g.action(CONFIRM);
        assert(g.detail && g.variantSelected == 0 && !g.canDownloadVersion());"""
new = """        g.action(CONFIRM);
        assert(g.gameActionMenu && !g.detail);
        g.action(DOWN); // Details follows Start / download when no completed job exists.
        g.action(CONFIRM);
        assert(g.detail && g.variantSelected == 0 && !g.canDownloadVersion());"""
if source.count(old) != 1:
    raise SystemExit("Expected exactly one legacy direct-details assertion in test_catalog.cpp")
catalog.write_text(source.replace(old, new, 1), encoding="utf-8")

swarm = root / "tests/test_torrent_swarm.py"
source = swarm.read_text(encoding="utf-8")
old = """                    s = socket.create_connection(('127.0.0.1', port), timeout=40)
                    s.sendall(b'\\x13BitTorrent protocol' + b'\\x00' * 8 + IHASH + os.urandom(20))
                    hs = exact(s, 68)
                    if hs[28:48] == IHASH: serve_pieces(s, {}, stats)"""
new = """                    with socket.create_connection(('127.0.0.1', port), timeout=40) as s:
                        s.sendall(b'\\x13BitTorrent protocol' + b'\\x00' * 8 + IHASH + os.urandom(20))
                        hs = exact(s, 68)
                        if hs[28:48] == IHASH: serve_pieces(s, {}, stats)"""
if source.count(old) != 1:
    raise SystemExit("Expected exactly one incoming-peer socket lifecycle in test_torrent_swarm.py")
swarm.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Updated upstream catalogue regression and closed incoming-peer test socket.")
