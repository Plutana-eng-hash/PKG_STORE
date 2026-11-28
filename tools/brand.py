#!/usr/bin/env python3
"""Apply PKG-Store identity and visual skin to pinned upstream PS4 source."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
if not (root/"Makefile").is_file() or not (root/"src/ui/Theme.h").is_file():
    raise SystemExit("Expected upstream NULL_store PS4 source")
def edit(rel,pairs):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    before=s
    for a,b in pairs: s=s.replace(a,b)
    if s!=before:
        p.write_text(s,encoding="utf-8",newline="\n")
        print("Updated",rel)
edit("src/ui/Theme.h",[
("0x050c0a","0x080610"),("0xb0c7bc","0xc8bddb"),("0x71877c","0x827493"),
("0x31b878","0x9b5cff"),("0x5ef0a8","0xc49aff"),("0x0a1a14","0x170d25"),
("Color(0.16f, 0.72f, 0.42f)","Color(0.48f, 0.20f, 0.88f)"),
("Color(0.035f, 0.085f, 0.066f, 0.96f)","Color(0.055f, 0.025f, 0.095f, 0.97f)"),
("constexpr int kGridColumns = 8;","constexpr int kGridColumns = 6;"),
("constexpr float kCardW = 195.0f;","constexpr float kCardW = 248.0f;"),
("constexpr float kCardH = 195.0f;","constexpr float kCardH = 224.0f;"),
("constexpr float kCardGapX = 24.0f;","constexpr float kCardGapX = 36.0f;"),
("constexpr float kCardPitchY = 219.0f;","constexpr float kCardPitchY = 254.0f;"),
("constexpr float kGridTop = 346.0f;","constexpr float kGridTop = 330.0f;")])
edit("src/torrent.c", [("#define PIPE 8", "#define PIPE 12"), ("#define MAX_CONN 60", "#define MAX_CONN 72")])
edit("src/ui/StoreState.h", [("static constexpr int kGridColumns = 8;", "static constexpr int kGridColumns = 6;"), ("static constexpr int kGridPage = 24;", "static constexpr int kGridPage = 18;")])
edit("src/sources_server.cpp",[
("NULL_store sources","PKG-Store sources"),("#0b1a14","#080610"),("#e8f5ee","#eee6fa"),
("#9fc4b2","#c8bddb"),("#122a20","#170d25"),("#1f4436","#382052"),
("#2a5643","#56327a"),("#2ecc8f","#9b5cff"),("#06231a","#ffffff"),
("#84a898","#a997bd"),("#5ee6a8","#c49aff")])
edit("Makefile",[
("CONTENT_ID := IV0000-NULL00001_00-NULLSTOR00000000","CONTENT_ID := IV0000-PKGS00001_00-PKGSTORE000000000"),
("TEST_PKG := build/NULL_store-test.pkg","TEST_PKG := build/PKG-Store-test.pkg")])
edit("tools/package.py",[
("CID='IV0000-NULL00001_00-NULLSTOR00000000'","CID='IV0000-PKGS00001_00-PKGSTORE000000000'"),
('def sfo(title="NULL_store",title_id="NULL00001",category="gde"):','def sfo(title="PKG-Store",title_id="PKGS00001",category="gde"):')])
for folder in ("src","assets"):
    base=root/folder
    for p in base.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in {".cpp",".h",".c",".md",".txt",".json",".xml"}: continue
        try: s=p.read_text(encoding="utf-8")
        except (UnicodeDecodeError,OSError): continue
        n=s.replace("NULL_store","PKG-Store")
        if n!=s:
            p.write_text(n,encoding="utf-8",newline="\n")
            print("Renamed",p.relative_to(root))
