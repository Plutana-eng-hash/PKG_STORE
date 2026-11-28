#!/usr/bin/env python3
"""Richer all-app PS4 Library cards and honest per-title performance preferences."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()

def edit(rel, pairs):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    for old,new,label in pairs:
        if old not in s:
            raise SystemExit(f"Missing library/performance anchor in {rel}: {label}")
        s=s.replace(old,new,1)
    p.write_text(s,encoding="utf-8",newline="\n")
    print("Patched",rel)

# Expand the installed-title inventory beyond the two most common user-app roots.
p=root/"src/ui/StoreState.h"
s=p.read_text(encoding="utf-8")
old='''const char* roots[]={"/user/app","/system_data/priv/mnt/app",
            "/mnt/ext0/user/app","/mnt/ext1/user/app",
            "/system_data/priv/mnt/ext0/user/app","/system_data/priv/mnt/ext1/user/app"};'''
new='''const char* roots[]={"/user/app","/system_data/priv/mnt/app",
            "/system/app","/system_ex/app",
            "/mnt/ext0/user/app","/mnt/ext1/user/app",
            "/system_data/priv/mnt/ext0/user/app","/system_data/priv/mnt/ext1/user/app"};'''
if old not in s: raise SystemExit("Installed app root list not found")
s=s.replace(old,new,1)
# Include root provenance in the category when SFO metadata is missing.
old='''if(app.category.empty())app.category="Installed game / app";
                app.kind="APP"; app.appPath=path;'''
new='''if(app.category.empty())app.category=(std::string(root).find("/system")==0 ? "System application" : "Installed game / app");
                app.kind=(std::string(root).find("/system")==0 ? "SYSTEM" : "APP"); app.appPath=path;'''
if old not in s: raise SystemExit("Library app classification anchor missing")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8",newline="\n")

edit("src/ui/StoreState.h",[
('struct LibraryApp { std::string titleId, title, version, category, appPath, iconPath, kind, pkgPath; uint64_t size=0; };',
 'struct LibraryApp { std::string titleId, title, version, category, appPath, iconPath, kind, pkgPath; uint64_t size=0; bool fpsBoostPreference=false, vsyncPreference=true, lowLatencyPreference=false; };','per-title performance preferences'),
('int librarySelected = 0;',
 'int librarySelected = 0, libraryPerformanceChoice = 0;\\n    bool libraryPerformanceMenu = false;','performance menu state'),
('return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings || sourceFilterPicker || sortPicker || debridPicker || downloadLocationPicker || installPicker || trailerOpen || screenshotOpen || versionPicker || libraryDeleteConfirm ||',
 'return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings || sourceFilterPicker || sortPicker || debridPicker || downloadLocationPicker || installPicker || trailerOpen || screenshotOpen || versionPicker || libraryDeleteConfirm || libraryPerformanceMenu ||','modal state'),
('''        std::sort(libraryApps.begin(),libraryApps.end(),[](const LibraryApp&a,const LibraryApp&b){
            if(a.kind!=b.kind)return a.kind<b.kind; return lower(a.title)<lower(b.title);
        });
        libraryScanStatus=''',
 '''        std::sort(libraryApps.begin(),libraryApps.end(),[](const LibraryApp&a,const LibraryApp&b){
            if(a.kind!=b.kind)return a.kind<b.kind; return lower(a.title)<lower(b.title);
        });
        for(auto& app:libraryApps) {
            if(app.titleId.empty() || app.kind=="PKG") continue;
            const std::string saved=readFile(data+"/performance/"+app.titleId+".ini");
            auto readFlag=[&](const char* key,bool fallback) {
                const std::string token=std::string(key)+"=";
                const size_t p=saved.find(token);
                return p==std::string::npos ? fallback : saved.compare(p+token.size(),1,"1")==0;
            };
            app.fpsBoostPreference=readFlag("fps_boost",false);
            app.vsyncPreference=readFlag("vsync",true);
            app.lowLatencyPreference=readFlag("low_latency",false);
        }
        libraryScanStatus=''','load per-game performance preferences'),
('''        if (libraryDeleteConfirm) {
            if (a == BACK) libraryDeleteConfirm=false;''',
 '''        if (libraryPerformanceMenu) {
            if(a==BACK){libraryPerformanceMenu=false;return;}
            if(a==UP)libraryPerformanceChoice=(libraryPerformanceChoice+2)%3;
            if(a==DOWN)libraryPerformanceChoice=(libraryPerformanceChoice+1)%3;
            if(a==CONFIRM && librarySelected>=0 && librarySelected<int(libraryApps.size())) {
                auto& app=libraryApps[librarySelected];
                if(libraryPerformanceChoice==0)app.fpsBoostPreference=!app.fpsBoostPreference;
                else if(libraryPerformanceChoice==1)app.vsyncPreference=!app.vsyncPreference;
                else app.lowLatencyPreference=!app.lowLatencyPreference;
                const std::string folder=data+"/performance";
                mkdir(folder.c_str(),0777);
                const std::string saved="fps_boost="+std::string(app.fpsBoostPreference?"1":"0")+"\\\\n"+
                    "vsync="+(app.vsyncPreference?"1":"0")+"\\\\n"+
                    "low_latency="+(app.lowLatencyPreference?"1":"0")+"\\\\n";
                if(!writeFile(folder+"/"+app.titleId+".ini",saved))notice="Could not save this game's performance preferences.";
                else notice="Saved preferences for "+app.title+". A compatible title-specific patch is required to apply them.";
            }
            return;
        }
        if (libraryDeleteConfirm) {
            if (a == BACK) libraryDeleteConfirm=false;''','performance menu actions'),
('''        if (tab == TAB_LIBRARY) {
            if(a==BACK){tab=TAB_ALL;return;}
            if(a==UP) librarySelected=std::max(0,librarySelected-1);
            if(a==DOWN) librarySelected=std::min(std::max(0,int(libraryApps.size())-1),librarySelected+1);
            if(a==MANAGE) libraryRefreshRequest=true;''',
 '''        if (tab == TAB_LIBRARY) {
            if(a==BACK){tab=TAB_ALL;return;}
            if(a==UP) librarySelected=std::max(0,librarySelected-4);
            if(a==DOWN) librarySelected=std::min(std::max(0,int(libraryApps.size())-1),librarySelected+4);
            if(a==LEFT) librarySelected=std::max(0,librarySelected-1);
            if(a==RIGHT) librarySelected=std::min(std::max(0,int(libraryApps.size())-1),librarySelected+1);
            if(a==PAGE_PREV) librarySelected=std::max(0,librarySelected-8);
            if(a==PAGE_NEXT) librarySelected=std::min(std::max(0,int(libraryApps.size())-1),librarySelected+8);
            if(a==CONFIRM && librarySelected>=0 && librarySelected<int(libraryApps.size()) && libraryApps[librarySelected].kind!="PKG") {
                libraryPerformanceMenu=true; libraryPerformanceChoice=0;
            }
            if(a==MANAGE) libraryRefreshRequest=true;''','card grid navigation and performance menu')
])

# Replace the original vertical list with a 4x2 grid of icon-led game/application cards.
p=root/"src/ui/StoreView.cpp"
v=p.read_text(encoding="utf-8")
start=v.find("void StoreView::drawLibrary(StoreState& s)")
end=v.find("// -- Dialogs",start)
if start<0 or end<0: raise SystemExit("Library view boundaries not found")
func=r'''void StoreView::drawLibrary(StoreState& s)
{
    r_.text("Your Library", kSafeX, 224, 46, kText);
    r_.text(std::to_string(s.libraryApps.size()) + " apps and package files" + kDot + "installed + system + USB storage",
            kSafeX, 262, kFontSmall, kAccentBright);
    r_.textFit(s.libraryScanStatus, kSafeX + 780.0f, 262, kFontSmall, kMuted, 850.0f);
    const int count=static_cast<int>(s.libraryApps.size());
    if(!count) {
        r_.textCentered("No readable installed apps or PKG files found",kScreenW*0.5f,520,kFontTitle,kText);
        r_.textCentered("L3 rescans internal, system and extended-storage app folders.",kScreenW*0.5f,576,kFontBody,kMuted);
    }
    constexpr int columns=4, pageSize=8;
    const int first=(s.librarySelected/pageSize)*pageSize;
    const float gap=22.0f, cardW=(kContentW-gap*(columns-1))/columns, cardH=306.0f;
    for(int i=first;i<std::min(first+pageSize,count);++i) {
        const int slot=i-first, col=slot%columns, row=slot/columns;
        const Rect card(kSafeX+col*(cardW+gap),292.0f+row*324.0f,cardW,cardH);
        ui::surface(r_,card,20.0f,i==s.librarySelected);
        if(i==s.librarySelected) ui::selectionReflection(r_,card,20.0f,reflection_,1.0f);
        const auto& app=s.libraryApps[i];
        const Rect art(card.x+12,card.y+12,card.w-24,178);
        const std::string cacheKey=app.titleId.empty()?app.pkgPath:app.titleId;
        auto found=libraryIcons_.find(cacheKey);
        if(found==libraryIcons_.end()&&!app.iconPath.empty()) {
            Image image;
            if(image.load(app.iconPath,256)) {
                Texture texture;
                if(texture.create(r_.backend(),image))
                    found=libraryIcons_.emplace(cacheKey,std::move(texture)).first;
            }
        }
        if(found!=libraryIcons_.end()&&found->second.valid()) r_.imageCover(found->second,art);
        else {
            r_.roundedRect(art,14.0f,kAccent.withAlpha(0.22f));
            const std::string mark=app.kind=="PKG"?"PKG":(app.titleId.empty()?"APP":app.titleId.substr(0,4));
            r_.textCentered(mark,art.x+art.w*0.5f,ui::baseline(r_,art.y+art.h*0.5f,34),34,kAccentBright);
        }
        const float tx=card.x+18, tw=card.w-36;
        r_.textFit(app.title,tx,card.y+224,25,kText,tw);
        std::string meta=app.kind=="PKG"?"INSTALLABLE PACKAGE":(app.kind=="SYSTEM"?"SYSTEM APP":"PS4 APP");
        if(!app.titleId.empty()) meta+=kDot+app.titleId;
        r_.textFit(meta,tx,card.y+253,kFontSmall,kAccentBright,tw);
        const std::string version=app.version.empty()?app.category:("Version "+app.version+kDot+app.category);
        r_.textFit(version,tx,card.y+280,17,kMuted,tw);
    }
    if(s.libraryPerformanceMenu && s.librarySelected>=0 && s.librarySelected<count) {
        const auto& app=s.libraryApps[s.librarySelected];
        const Rect frame=dialog(1080,650,"Game performance preferences");
        r_.textFit(app.title+"  ·  "+app.titleId,frame.x+56,frame.y+126,kFontBody,kAccentBright,frame.w-112);
        r_.textLines("These are saved per-game preferences only. A compatible game-specific patch or loader must apply them; stock PS4 APIs cannot force FPS or VSync changes for every game.",frame.x+56,frame.y+174,kFontSmall,kMuted,frame.w-112,3);
        const std::string names[3]={"FPS boost patch preference","VSync override preference","Low-latency patch preference"};
        const std::string values[3]={app.fpsBoostPreference?"Requested":"Default",app.vsyncPreference?"On (default)":"Off (requested)",app.lowLatencyPreference?"Requested":"Default"};
        for(int n=0;n<3;n++) {
            const Rect r(frame.x+56,frame.y+300+n*76,frame.w-112,62);
            option(r,names[n]+std::string("     ")+values[n],kFontBody,s.libraryPerformanceChoice==n);
        }
        r_.textFit("No overclocking, kernel changes, or unsupported game modifications are performed.",frame.x+56,frame.y+550,kFontSmall,kWarning,frame.w-112);
        dialogHints(frame,{{{Key::Cross},"Toggle preference"},{{Key::Circle},"Close"}});
    }
    ui::hintsUntil(r_,kContentRight,kHintTop,
        {{{Key::Cross},"Performance options"},{{Key::L3},"Refresh"},{{Key::Triangle},"Uninstall"},
         {{Key::Square},"Export PKG"},{{Key::Circle},"Back"}},kKeySize);
}

'''
v=v[:start]+func+v[end:]
# Ensure the library performance panel is drawn above any ordinary screen.
p.write_text(v,encoding="utf-8",newline="\n")
print("Added app cards, broader app discovery and transparent per-game performance preferences.")
