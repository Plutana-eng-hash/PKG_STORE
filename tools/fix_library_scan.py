#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()

def patch(path, old, new):
    p=root/path; s=p.read_text(encoding="utf-8")
    if old not in s: raise SystemExit(f"Missing patch target in {path}: {old[:70]!r}")
    p.write_text(s.replace(old,new),encoding="utf-8",newline="\n")

patch("src/ui/StoreState.h",
"struct LibraryApp { std::string titleId, title, version, category, appPath, iconPath; };",
"struct LibraryApp { std::string titleId, title, version, category, appPath, iconPath, kind, pkgPath; uint64_t size=0; };")
patch("src/ui/StoreState.h",
"bool libraryDeleteRequest = false, libraryExportRequest = false;",
"bool libraryDeleteRequest = false, libraryDeletePkgRequest = false, libraryExportRequest = false;")
p=root/"src/ui/StoreState.h"; s=p.read_text(encoding="utf-8")
start=s.find("    std::string libraryScanStatus =")
if start<0:
    marker=s.find("    void scanInstalledApps() {")
    if marker<0: raise SystemExit("Library scanner marker missing")
    start=s.rfind("\n",0,marker)+1
end=s.find("\n    // One source writes the title ID",start)
if end<0: raise SystemExit("Library scanner end marker missing")
scanner=r'''    std::string libraryScanStatus = "Not scanned";
    static void scanPkgFolder(const std::string& folder, int depth,
                              std::set<std::string>& seen, std::vector<LibraryApp>& out) {
        if (depth < 0) return;
        DIR* dir=opendir(folder.c_str()); if(!dir) return;
        while(auto* ent=readdir(dir)) {
            std::string name=ent->d_name;
            if(name=="."||name=="..") continue;
            std::string path=folder+"/"+name; struct stat st={};
            if(stat(path.c_str(),&st)!=0) continue;
            if(S_ISDIR(st.st_mode)) {
                if(depth>0) scanPkgFolder(path,depth-1,seen,out);
                continue;
            }
            if(!S_ISREG(st.st_mode)||name.size()<4) continue;
            std::string ext=name.substr(name.size()-4);
            for(char& c:ext)c=static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
            if(ext!=".pkg"||!seen.insert(path).second)continue;
            LibraryApp item; item.title=name; item.category="Installable PKG";
            item.kind="PKG"; item.pkgPath=path; item.appPath=path;
            item.size=static_cast<uint64_t>(st.st_size); out.push_back(std::move(item));
        }
        closedir(dir);
    }
    void scanInstalledApps() {
        libraryApps.clear();
#ifndef PORTAL_HOST
        const char* roots[]={"/user/app","/system_data/priv/mnt/app",
            "/mnt/ext0/user/app","/mnt/ext1/user/app",
            "/system_data/priv/mnt/ext0/user/app","/system_data/priv/mnt/ext1/user/app"};
        std::set<std::string> seenTitles;
        unsigned opened=0,dirs=0,installed=0; int lastError=0;
        for(const char* root:roots) {
            DIR* dir=opendir(root); if(!dir){lastError=errno;continue;} ++opened;
            while(auto* ent=readdir(dir)) {
                std::string folder=ent->d_name;
                if(folder=="."||folder=="..")continue;
                std::string path=std::string(root)+"/"+folder; struct stat st={};
                if(stat(path.c_str(),&st)!=0||!S_ISDIR(st.st_mode))continue; ++dirs;
                std::string sfo=readFile(path+"/sce_sys/param.sfo");
                if(sfo.empty())sfo=readFile("/user/appmeta/"+folder+"/param.sfo");
                std::string id=sfoText(sfo,"TITLE_ID");
                if(id.empty()&&folder.size()==9&&folder.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")==std::string::npos)id=folder;
                if(id.size()!=9||id.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")!=std::string::npos)continue;
                bool hasPkg=access((path+"/app.pkg").c_str(),R_OK)==0;
                if(sfo.empty()&&!hasPkg)continue;
                if(!seenTitles.insert(id).second)continue;
                LibraryApp app; app.titleId=id; app.title=sfoText(sfo,"TITLE");
                app.version=sfoText(sfo,"APP_VER"); app.category=sfoText(sfo,"CATEGORY");
                if(app.title.empty())app.title=id;
                if(app.category.empty())app.category="Installed game / app";
                app.kind="APP"; app.appPath=path; app.iconPath="/user/appmeta/"+id+"/icon0.png";
                if(access(app.iconPath.c_str(),R_OK)!=0)app.iconPath=path+"/sce_sys/icon0.png";
                struct stat ps={}; if(hasPkg&&stat((path+"/app.pkg").c_str(),&ps)==0)app.size=static_cast<uint64_t>(ps.st_size);
                libraryApps.push_back(std::move(app)); ++installed;
            }
            closedir(dir);
        }
        std::set<std::string> seenPkgs;
        scanPkgFolder(downloadBase.empty()?data:downloadBase,3,seenPkgs,libraryApps);
        scanPkgFolder(data,2,seenPkgs,libraryApps);
        scanPkgFolder("/user/data",2,seenPkgs,libraryApps);
        for(int i=0;i<8;i++) {
            scanPkgFolder("/mnt/usb"+std::to_string(i),2,seenPkgs,libraryApps);
            scanPkgFolder("/mnt/ext"+std::to_string(i),2,seenPkgs,libraryApps);
        }
        std::sort(libraryApps.begin(),libraryApps.end(),[](const LibraryApp&a,const LibraryApp&b){
            if(a.kind!=b.kind)return a.kind<b.kind; return lower(a.title)<lower(b.title);
        });
        libraryScanStatus="App roots "+std::to_string(opened)+"/"+std::to_string(sizeof(roots)/sizeof(roots[0]))+
            "; folders "+std::to_string(dirs)+"; installed "+std::to_string(installed)+
            "; PKG files "+std::to_string(libraryApps.size()-installed);
        if(!opened)libraryScanStatus+="; filesystem error "+std::to_string(lastError);
#else
        libraryScanStatus="PS4 filesystem scan unavailable in host build";
#endif
        librarySelected=std::max(0,std::min(librarySelected,int(libraryApps.size())-1));
    }
'''
s=s[:start]+scanner+s[end:]
s=s.replace("#include <unistd.h>","#include <unistd.h>\n#include <cerrno>\n#include <cctype>\n#include <cstdio>")
# The existing uninstall confirmation also confirms permanent PKG deletion.
s=s.replace('if (menuChoice==1) libraryDeleteRequest=true;',
'''if (menuChoice==1) {
                if(librarySelected>=0&&librarySelected<int(libraryApps.size())&&libraryApps[librarySelected].kind=="PKG") libraryDeletePkgRequest=true;
                else libraryDeleteRequest=true;
            }''')
p.write_text(s,encoding="utf-8",newline="\n")

# Distinguish app and PKG rows in the Library UI.
p=root/"src/ui/StoreView.cpp"; v=p.read_text(encoding="utf-8")
v=v.replace('std::to_string(s.libraryApps.size()) + " installed applications" + kDot + "PS4 title metadata"',
            'std::to_string(s.libraryApps.size()) + " library items" + kDot + "installed apps + PKG files"')
v=v.replace('"No user-installed apps found"','"No installed apps or PKG files found"')
v=v.replace('r_.textCentered("Press L3 to rescan the PS4 application folders.", kScreenW * 0.5f, 592, kFontBody, kMuted);',
            'r_.textCentered("L3 rescans installed apps and PKG files in internal / USB storage.", kScreenW * 0.5f, 592, kFontBody, kMuted);')
v=v.replace('r_.textCentered("L3 rescans installed apps and PKG files in internal / USB storage.", kScreenW * 0.5f, 592, kFontBody, kMuted);',
            'r_.textCentered("L3 rescans installed apps and PKG files in internal / USB storage.", kScreenW * 0.5f, 592, kFontBody, kMuted);\\n        r_.textCentered(s.libraryScanStatus, kScreenW * 0.5f, 620, 17, kAccentBright);')
v=v.replace('r_.textCentered(app.titleId.substr(0, 4), iconBox.x + iconBox.w * 0.5f,',
            'r_.textCentered(app.kind == "PKG" ? "PKG" : app.titleId.substr(0, 4), iconBox.x + iconBox.w * 0.5f,')
v=v.replace('const std::string facts = app.titleId + kDot + "v" + (app.version.empty() ? "unknown" : app.version) +\n                                  kDot + (app.category.empty() ? "Installed app" : app.category);',
            'const std::string facts = app.kind == "PKG" ?  (std::string("PKG FILE") + kDot + app.category) :\n            (app.titleId + kDot + "v" + (app.version.empty() ? "unknown" : app.version) + kDot + app.category);')
v=v.replace('const Rect frame = dialog(900, 390, "Uninstall this application?");\n            const auto& app=s.libraryApps[std::min(s.librarySelected,std::max(0,int(s.libraryApps.size())-1))];',
            'const auto& app=s.libraryApps[std::min(s.librarySelected,std::max(0,int(s.libraryApps.size())-1))];\n            const bool isPkg=app.kind=="PKG";\n            const Rect frame = dialog(900, 390, isPkg ? "Delete this PKG file?" : "Uninstall this application?");')
v=v.replace('"Uses the PS4 application manager. Saved data is not included."',
            'isPkg ? "Permanently deletes this .pkg file from its current storage location." : "Uses the PS4 application manager. Saved data is not included."')
v=v.replace('"Uninstall app",kFontBody,s.menuChoice==1);',
            '(isPkg ? "Delete PKG file" : "Uninstall app"),kFontBody,s.menuChoice==1);')
p.write_text(v,encoding="utf-8",newline="\n")

# Handle PKG file deletion and allow Square to export a selected PKG file.
p=root/"src/app/Application.cpp"; a=p.read_text(encoding="utf-8")
needle='''    if(ui.libraryExportRequest){
        ui.libraryExportRequest=false;'''
insert='''    if(ui.libraryDeletePkgRequest){
        ui.libraryDeletePkgRequest=false;
        if(ui.librarySelected>=0&&ui.librarySelected<int(ui.libraryApps.size())){
            const auto item=ui.libraryApps[ui.librarySelected];
            if(item.kind=="PKG"&&!item.pkgPath.empty()&&unlink(item.pkgPath.c_str())==0){
                ui.notice="Deleted "+item.title; ui.scanInstalledApps();
            } else ui.notice="Could not delete the selected PKG file.";
        }
    }
    if(ui.libraryExportRequest){
        ui.libraryExportRequest=false;'''
if needle not in a: raise SystemExit("Application export handler not found")
a=a.replace(needle,insert,1)
a=a.replace('''    std::string source;
    for(const auto& job:ui.jobs){''','''    std::string source;
    if(app.kind=="PKG") source=app.pkgPath;
    for(const auto& job:ui.jobs){''',1)
a=a.replace('''    if(source.empty()){
        error="The PS4 does not retain the original PKG after installation. Download the matching PKG first, then export it here.";
        return false;
    }''','''    if(source.empty() && app.kind!="PKG"){
        error="The PS4 does not retain the original PKG after installation. Download the matching PKG first, then export it here.";
        return false;
    }''',1)
a=a.replace('const std::string destination=folder+"/"+app.titleId+".pkg";',
            'const std::string destination=folder+"/"+(app.kind=="PKG" ? app.title : app.titleId+".pkg");',1)
p.write_text(a,encoding="utf-8",newline="\n")

# Generate a very simple near-black and purple box logo with PKG as the only word.
icon=r'''#!/usr/bin/env python3
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT=Path(__file__).resolve().parents[1]
BRAND=ROOT/"assets"/"brand"
FONTS=[Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf")]
FONT=next((p for p in FONTS if p.exists()),FONTS[0])
def mark(size=256):
    k=size/512; im=Image.new("RGBA",(size,size),(0,0,0,0)); d=ImageDraw.Draw(im)
    P=lambda a:[(int(x*k),int(y*k)) for x,y in a]
    d.polygon(P([(116,160),(256,88),(396,160),(256,236)]),fill=(157,91,255,255))
    d.polygon(P([(116,160),(256,236),(256,402),(116,322)]),fill=(69,31,123,255))
    d.polygon(P([(256,236),(396,160),(396,322),(256,402)]),fill=(104,47,181,255))
    d.line(P([(116,160),(256,236),(396,160)]),fill=(221,199,255,255),width=max(2,int(5*k)))
    d.line(P([(256,236),(256,402)]),fill=(187,144,255,255),width=max(2,int(5*k)))
    d.line(P([(186,122),(256,160),(326,122)]),fill=(42,18,72,255),width=max(2,int(10*k)))
    return im
def icon(path):
    im=Image.new("RGBA",(512,512),(7,5,14,255))
    glow=Image.new("RGBA",(512,512),(0,0,0,0)); ImageDraw.Draw(glow).ellipse((100,10,412,390),fill=(100,40,180,70))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(65)))
    im.alpha_composite(mark(370),(71,18))
    d=ImageDraw.Draw(im); f=ImageFont.truetype(str(FONT),86); b=d.textbbox((0,0),"PKG",font=f)
    d.text(((512-(b[2]-b[0]))//2,400-b[1]),"PKG",font=f,fill=(229,216,255,255))
    path.parent.mkdir(parents=True,exist_ok=True); im.save(path,format="PNG",optimize=True)
def main():
    BRAND.mkdir(parents=True,exist_ok=True)
    mark().save(BRAND/"nullstore-bag.png",format="PNG",optimize=True)
    icon(BRAND/"store-icon.png"); icon(BRAND/"service-icon.png"); icon(ROOT/"sce_sys"/"icon0.png")
if __name__=="__main__": main()
'''
(root/"tools/build_icons.py").write_text(icon,encoding="utf-8",newline="\n")
print("Library now scans installed PS4 titles and stored PKG files; PKG branding generator replaced.")
