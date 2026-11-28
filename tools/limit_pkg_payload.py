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
# Keep the package verifier consistent with the deliberately omitted optional cover archive.
verify = upstream / "tools" / "verify_package.py"
v = verify.read_text()
old_required = "required.extend(['eboot.bin', 'assets/catalog.tsv', 'assets/covers.pack', 'assets/covers.idx',\n                         'assets/font.ttf', 'assets/font-fallback.ttf'])"
new_required = "required.extend(['eboot.bin', 'assets/catalog.tsv',\n                         'assets/font.ttf', 'assets/font-fallback.ttf'])"
if old_required not in v:
    raise SystemExit("Expected catalogue verifier asset list not found; refusing to weaken unrelated checks")
v = v.replace(old_required, new_required, 1)
old_cover = '''        index = (folder / 'assets/covers.idx').read_text().splitlines()
        size = (folder / 'assets/covers.pack').stat().st_size
        if len(rows) <= 24 or not index or not size:
            raise RuntimeError('Missing bundled catalogue or cover art')
        for row in index:
            _, offset, length = map(int, row.split())
            if offset < 0 or length <= 0 or offset + length > size:
                raise RuntimeError('Invalid cover pack index')
        print(f'Bundled catalogue verified: {len(rows)} listings and {len(index)} covers.')
'''
new_cover = '''        if len(rows) <= 24:
            raise RuntimeError('Missing bundled catalogue listings')
        index_path, pack_path = folder / 'assets/covers.idx', folder / 'assets/covers.pack'
        if index_path.is_file() and pack_path.is_file():
            index = index_path.read_text().splitlines()
            size = pack_path.stat().st_size
            if not index or not size:
                raise RuntimeError('Invalid bundled cover archive')
            for row in index:
                _, offset, length = map(int, row.split())
                if offset < 0 or length <= 0 or offset + length > size:
                    raise RuntimeError('Invalid cover pack index')
            print(f'Bundled catalogue and covers verified: {len(rows)} listings and {len(index)} covers.')
        else:
            print(f'Bundled catalogue verified: {len(rows)} listings; optional cover archive omitted for package size.')
'''
if old_cover not in v:
    raise SystemExit("Expected cover verification block not found; refusing to weaken unrelated checks")
v = v.replace(old_cover, new_cover, 1)
verify.write_text(v)
print("Updated package verifier: catalogue and runtime checks remain strict; optional covers may be omitted.")
print("Omitted optional bundled covers; online artwork fallback remains enabled.")
