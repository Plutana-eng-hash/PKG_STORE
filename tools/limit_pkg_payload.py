#!/usr/bin/env python3
"""Omit optional bundled covers from the installable package.

The pinned LibOrbisPkg PkgTool fails during its final outer-PFS SHA256 pass
when the ~70 MiB cover archive is present. CoverCache supports an absent
bundled archive and continues to use cached/local artwork and online fetches.
"""
from pathlib import Path
import sys

upstream = Path(sys.argv[1]).resolve()
script = upstream / "tools" / "package.py"
source = script.read_text()
needle = '''    paths = [p for p in paths if p.relative_to(ROOT).as_posix() not in excluded and
             not p.relative_to(ROOT).as_posix().startswith("assets/service/sce_module/")]
'''
replacement = needle + '''    # The bundled cover archive is optional; artwork is fetched on demand.
    paths = [p for p in paths if p.relative_to(ROOT).as_posix() not in
             {"assets/covers.pack", "assets/covers.idx"}]
'''
if needle not in source:
    raise SystemExit("Expected package asset filter not found; refusing to patch")
if replacement not in source:
    source = source.replace(needle, replacement)
    script.write_text(source)
print("Omitted optional bundled covers; online artwork fallback remains enabled.")
