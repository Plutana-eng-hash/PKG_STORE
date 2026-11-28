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
("constexpr int kGridRows = 3;","constexpr int kGridRows = 2;"),
("constexpr float kCardW = 195.0f;","constexpr float kCardW = 252.0f;"),
("constexpr float kCardH = 195.0f;","constexpr float kCardH = 246.0f;"),
("constexpr float kCardGapX = 24.0f;","constexpr float kCardGapX = 24.0f;"),
("constexpr float kCardPitchY = 219.0f;","constexpr float kCardPitchY = 278.0f;"),
("constexpr float kGridTop = 346.0f;","constexpr float kGridTop = 370.0f;")])
edit("src/torrent.c", [
("#define PIPE 8", "#define PIPE 12"),
("#define MAX_CAND 2000", "#define MAX_CAND 6000"),
("#define DHT_MAX 256", "#define DHT_MAX 512"),
("queries<250", "queries<400"),
("struct{uint32_t tx,ip;uint16_t port;int64_t sent;int used;} fl[8];", "struct{uint32_t tx,ip;uint16_t port;int64_t sent;int used;} fl[16];"),
("for(int s=0;s<8;s++)if(fl[s].used&&tnow-fl[s].sent>3000)", "for(int s=0;s<16;s++)if(fl[s].used&&tnow-fl[s].sent>3000)"),
("while(inflight<8&&queries<400)", "while(inflight<16&&queries<400)"),
("now-c->since_choked>150000", "now-c->since_choked>30000"),
("cd->retry_at=now+120000", "cd->retry_at=now+20000"),
("if(now-last_opt>=30000&&n>4){last_opt=now;for(int k=0;k<MAX_CONN;k++)conns[k].optimistic=0;conns[order[4+session_random()%(n-4)]].optimistic=1;}", "if(now-last_opt>=15000&&n>4){last_opt=now;for(int k=0;k<MAX_CONN;k++)conns[k].optimistic=0;for(int slot=0;slot<2&&slot<n-4;slot++){int pick;do{pick=4+(int)(session_random()%(unsigned)(n-4));}while(conns[order[pick]].optimistic);conns[order[pick]].optimistic=1;}}"),
("for(int s=0;s<8;s++)if(fl[s].used&&fl[s].tx==be32(tx->s)", "for(int s=0;s<16;s++)if(fl[s].used&&fl[s].tx==be32(tx->s)"),
("&numwant=200&compact=1", "&numwant=400&compact=1"),
("#define MIN_USEFUL_PEERS 5", "#define MIN_USEFUL_PEERS 8"),
("#define MIN_ELIGIBLE_PEERS 10", "#define MIN_ELIGIBLE_PEERS 20"),
("#define MAX_CONN 60", "#define MAX_CONN 80"),
("#define MAX_HALF 24", "#define MAX_HALF 32"),
("#define MAX_REQ 128", "#define MAX_REQ 256"),
("int target=16+(int)(c->rate*1.5/BLOCK)", "int target=16+(int)(c->rate*3.0/BLOCK)"),
("else{if(cd->fails<255)cd->fails++;unsigned shift=cd->fails?cd->fails-1:0;if(shift>3)shift=3;cd->retry_at=now+(15000LL<<shift);}", "else{if(cd->fails<255)cd->fails++;unsigned shift=cd->fails?cd->fails-1:0;if(shift>3)shift=3;cd->retry_at=now+(15000LL<<shift);}"),
("else if(c->kind==K_CHOKED)cd->retry_at=now+120000;", "else if(c->kind==K_CHOKED)cd->retry_at=now+30000;"),
("int max_half=socket_compat?12:MAX_HALF;", "int max_half=socket_compat?20:MAX_HALF;"),
("attempted<8;attempted++", "attempted<16;attempted++")
])
edit("src/torrent.c", [
("fill_requests(t,c,now);", "if(now-start>=10000)fill_requests(t,c,now);"),
("if(now-last_report>=500){last_report=now;unsigned peers=0,choking=0;for(int k=0;k<MAX_CONN;k++)if(conns[k].state==PS_ACTIVE){peers++;if(conns[k].peer_choking)choking++;}\n            char ph[200];\n            if(g_last_block&&now-g_last_block<10000)snprintf(ph,sizeof ph,\"Downloading\");\n            else if(!known){unsigned ok=0,bad=0;char ds[120];pthread_mutex_lock(&st_lock);for(size_t i=0;i<ntrk;i++){if(trk[i].last_success)ok++;else if(trk[i].fails)bad++;}snprintf(ds,sizeof ds,\"%s\",dht_status);pthread_mutex_unlock(&st_lock);\n                snprintf(ph,sizeof ph,\"Finding peers (trackers: %u ok, %u failing; %s)\",ok,bad,ds);}\n            else if(!peers)snprintf(ph,sizeof ph,\"Connecting to peers: 0 connected, %u known\",(unsigned)known);\n            else snprintf(ph,sizeof ph,\"Waiting for peers to send data: %u connected, %u choking us\",peers,choking);\n            report_now(ph,peers);}",
"if(now-last_report>=500){last_report=now;unsigned peers=0,choking=0,connecting=0;for(int k=0;k<MAX_CONN;k++){if(conns[k].state==PS_ACTIVE){peers++;if(conns[k].peer_choking)choking++;}else if(conns[k].state)connecting++;}\n            unsigned failed=stats.refused+stats.timeout+stats.unreach+stats.other+stats.hs_fail+stats.choked_out+stats.idle_out+stats.banned;\n            char ph[200];\n            if(now-start<10000)snprintf(ph,sizeof ph,\"Searching peers: %u connected, %u connecting, %u failed; download starts in %u s\",peers,connecting,failed,(unsigned)((10000-(now-start)+999)/1000));\n            else if(g_last_block&&now-g_last_block<10000)snprintf(ph,sizeof ph,\"Downloading: %u connected, %u failed\",peers,failed);\n            else if(!known){unsigned ok=0,bad=0;char ds[120];pthread_mutex_lock(&st_lock);for(size_t i=0;i<ntrk;i++){if(trk[i].last_success)ok++;else if(trk[i].fails)bad++;}snprintf(ds,sizeof ds,\"%s\",dht_status);pthread_mutex_unlock(&st_lock);\n                snprintf(ph,sizeof ph,\"Finding peers: %u connected, %u connecting, %u failed; trackers %u ok/%u failing; %s\",peers,connecting,failed,ok,bad,ds);}\n            else snprintf(ph,sizeof ph,\"Peers: %u connected, %u connecting, %u failed, %u choking us\",peers,connecting,failed,choking);\n            report_now(ph,peers);}")
])
edit("src/service_main.cpp",[
("#include <orbis/SystemService.h>","#include <orbis/SystemService.h>\n#include <orbis/libkernel.h>"),
("#ifdef NULLSTORE_PACKAGED_WORKER\nint runPackagedWorker(){",
"""#ifdef NULLSTORE_PACKAGED_WORKER
struct WorkerSdkBackup { uint32_t uid,ruid,rgid,groups; uint64_t paid,caps[2]; void *prison,*cdir,*jdir,*rdir; };
static_assert(sizeof(WorkerSdkBackup)==72,"GoldHEN backup ABI");
extern "C" long workerSystemCall(long,...);
__asm__(".text\\n.globl workerSystemCall\\nworkerSystemCall:\\nxor %rax,%rax\\nmov %rcx,%r10\\nsyscall\\njc 1f\\nret\\n1: neg %rax\\nret\\n");
static bool workerPermissionElevation(std::string&error){
    const long sdk=workerSystemCall(500,0,0);
    if((uint32_t)sdk==0x100){WorkerSdkBackup backup={};long code=workerSystemCall(500,2,&backup);if(code==0)return true;char message[160];snprintf(message,sizeof message,"GoldHEN permission request failed (%ld).",code);error=message;return false;}
    const char*paths[]={"/app0/assets/service/compat-jb.prx","/app0/sce_module/compat-jb.prx","/system/vsh/app/PRTS00001/sce_module/compat-jb.prx"};int last=-1;
    for(const char*path:paths){int module=sceKernelLoadStartModule(path,0,0,0,0,0);if(module<0){last=module;continue;}void*enter=nullptr;if(sceKernelDlsym(module,"jailbreak_me",&enter)==0&&enter){int code=((int(*)())enter)();if(code==0)return true;last=code;}}
    char message[200];snprintf(message,sizeof message,"Permission plugin could not grant worker access (0x%08X); SDK probe 0x%08X.",(unsigned)last,(unsigned)sdk);error=message;return false;
}
int runPackagedWorker(){"""),
("    serviceLog(\"Packaged worker started by request from the Downloads menu or service setup\");",
"""    serviceLog("Packaged worker started by request from the Downloads menu or service setup");
    std::string workerPermissionError;
    serviceLog("worker permission elevation begin");
    bool workerPermitted=workerPermissionElevation(workerPermissionError);
    serviceLogReopen();
    serviceLog("worker permission elevation result=%d uid=%d error=%s",workerPermitted?1:0,getuid(),workerPermissionError.c_str());
    if(!workerPermitted)serviceLog("continuing with ordinary app permissions: %s",workerPermissionError.c_str());""")]);
edit("src/ui/StoreView.cpp",[
("{0} peers","{0} connected"),
("tr(\"UP TO 2 ACTIVE DOWNLOADS\")","tr(\"LIVE PEER STATUS · UP TO 2 ACTIVE DOWNLOADS\")"),
("const char* const kTabs[] = { \"All games\", \"Favorites\", \"2024 & newer\", \"Downloads\" };", "const char* const kTabs[] = { \"Discover\", \"Saved\", \"New releases\", \"Downloads\" };"),
("const char* const kCollections[] = { \"ALL GAMES\", \"FAVORITES\", \"2024 & NEWER\", \"DOWNLOADS\" };", "const char* const kCollections[] = { \"DISCOVER\", \"SAVED\", \"NEW RELEASES\", \"DOWNLOADS\" };")])
edit("src/ui/StoreState.h", [("static constexpr int kGridColumns = 8;", "static constexpr int kGridColumns = 6;"), ("static constexpr int kGridPage = 24;", "static constexpr int kGridPage = 12;")])
edit("src/sources_server.cpp",[
("NULL_store sources","PKG-Store sources"),("#0b1a14","#080610"),("#e8f5ee","#eee6fa"),
("#9fc4b2","#c8bddb"),("#122a20","#170d25"),("#1f4436","#382052"),
("#2a5643","#56327a"),("#2ecc8f","#9b5cff"),("#06231a","#ffffff"),
("#84a898","#a997bd"),("#5ee6a8","#c49aff")])
edit("Makefile",[
("CONTENT_ID := IV0000-NULL00001_00-NULLSTOR00000000","CONTENT_ID := IV0000-PKGS00001_00-PKGSTORE00000000"),
("TEST_PKG := build/NULL_store-test.pkg","TEST_PKG := build/PKG-Store-test.pkg")])
edit("tools/package.py",[
("CID='IV0000-NULL00001_00-NULLSTOR00000000'","CID='IV0000-PKGS00001_00-PKGSTORE00000000'"),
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

edit("tools/build_icons.py",[
("from PIL import Image, ImageDraw, ImageFont, ImageFilter","from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps"),
("bag = Image.open(SOURCE).convert(\"RGBA\")","bag = Image.open(SOURCE).convert(\"RGBA\")\n    # Recolour the source logo used inside the app, not just icon0.png.\n    alpha = bag.getchannel(\"A\")\n    bag = ImageOps.colorize(ImageOps.grayscale(bag.convert(\"RGB\")), black=(30, 10, 48), white=(225, 204, 255)).convert(\"RGBA\")\n    bag.putalpha(alpha)\n    # New PKG-Store insignia: preserve the bag silhouette, add a fine violet frame and glints.\n    mark = ImageDraw.Draw(bag)\n    w, h = bag.size\n    edge = max(2, min(w, h) // 48)\n    inset = max(4, min(w, h) // 20)\n    mark.rounded_rectangle((inset, inset, w-inset, h-inset), radius=min(w, h)//7, outline=(190, 145, 255, 205), width=edge)\n    sx, sy = int(w * 0.79), int(h * 0.23)\n    r = max(3, min(w, h) // 22)\n    mark.polygon([(sx, sy-r*2), (sx+r//2, sy-r//2), (sx+r*2, sy), (sx+r//2, sy+r//2), (sx, sy+r*2), (sx-r//2, sy+r//2), (sx-r*2, sy), (sx-r//2, sy-r//2)], fill=(230, 211, 255, 235))\n    sx2, sy2 = int(w * 0.20), int(h * 0.76)\n    mark.ellipse((sx2-r//2, sy2-r//2, sx2+r//2, sy2+r//2), fill=(174, 120, 255, 230))\n    bag.save(SOURCE, format=\"PNG\", optimize=True)"),
("top, bottom = (3, 30, 22), (8, 64, 39)","top, bottom = (9, 4, 18), (42, 15, 72)"),
("bag = bag.resize((338, 338), Image.Resampling.LANCZOS)\n    image.alpha_composite(bag, (87, 22))","bag = bag.resize((338, 338), Image.Resampling.LANCZOS)\n    bag_alpha = bag.getchannel(\"A\")\n    bag = ImageOps.colorize(ImageOps.grayscale(bag.convert(\"RGB\")), black=(25, 9, 42), white=(225, 204, 255)).convert(\"RGBA\")\n    bag.putalpha(bag_alpha)\n    image.alpha_composite(bag, (87, 22))")
])

# Peer scheduling fix: promote fresh tracker/DHT discoveries over stale resume-cache
# entries, rank candidates by source and failure history, and cap concurrent dials.
edit("src/torrent.c", [
("static int add_candidate(uint32_t ip,uint16_t port,int src){\n    if(!valid_peer(ip,port))return 0;int added=0;\n    pthread_mutex_lock(&st_lock);\n    size_t i=0;for(;i<ncands;i++)if(cands[i].ip==ip&&cands[i].port==port)break;\n    if(i==ncands&&cands&&ncands<MAX_CAND){memset(&cands[ncands],0,sizeof cands[0]);cands[ncands].ip=ip;cands[ncands].port=port;cands[ncands].src=(uint8_t)src;ncands++;src_count[src]++;added=1;}\n    if(i<ncands)cands[i].seen=(uint32_t)time(NULL);\n    pthread_mutex_unlock(&st_lock);return added;\n}",
"static int add_candidate(uint32_t ip,uint16_t port,int src){\n    if(!valid_peer(ip,port)||src<0||src>=SRC_COUNT)return 0;int added=0;\n    pthread_mutex_lock(&st_lock);\n    size_t i=0;for(;i<ncands;i++)if(cands[i].ip==ip&&cands[i].port==port)break;\n    if(i==ncands&&cands&&ncands<MAX_CAND){memset(&cands[ncands],0,sizeof cands[0]);cands[ncands].ip=ip;cands[ncands].port=port;cands[ncands].src=(uint8_t)src;ncands++;src_count[src]++;added=1;}\n    if(i<ncands){cand_t*cd=&cands[i];cd->seen=(uint32_t)time(NULL);if(src<cd->src){cd->src=(uint8_t)src;if(cd->state==C_IDLE&&cd->fails<3)cd->retry_at=0;}}\n    pthread_mutex_unlock(&st_lock);return added;\n}"),
("int max_half=socket_compat?20:MAX_HALF;\n         for(int attempted=0;now>=session_current()->ctx_connect_retry_at&&open<conn_cap&&half<max_half&&attempted<16;attempted++){\n            int ci=-1;pthread_mutex_lock(&st_lock);\n            for(int pass=0;pass<3&&ci<0;pass++)for(size_t s=0;s<ncands;s++){size_t i=(cursor+s)%ncands;cand_t*cd=&cands[i];if(cd->state!=C_IDLE||cd->retry_at>now)continue;if(pass==0&&!cd->worked)continue;if(pass==1&&cd->fails)continue;ci=(int)i;cursor=(int)((i+1)%ncands);break;}\n            pthread_mutex_unlock(&st_lock);\n            if(ci<0)break;int began=conn_start(ci,now);if(!began)break;if(began>0){open++;half++;}}",
"int max_half=socket_compat?8:12;\n         for(int attempted=0;now>=session_current()->ctx_connect_retry_at&&open<conn_cap&&half<max_half&&attempted<4;attempted++){\n            int ci=-1;pthread_mutex_lock(&st_lock);int best=0x7fffffff;\n            for(size_t i=0;i<ncands;i++){cand_t*cd=&cands[i];if(cd->state!=C_IDLE||cd->retry_at>now)continue;\n                int age=(int)((uint32_t)time(NULL)-cd->seen);if(age<0)age=0;if(age>3600)age=3600;\n                int score=(int)cd->src*100000+(int)cd->fails*1000+(cd->worked?0:100)+age/10;\n                if(score<best){best=score;ci=(int)i;}}\n            if(ci>=0)cursor=(ci+1)%(int)(ncands?ncands:1);\n            pthread_mutex_unlock(&st_lock);\n            if(ci<0)break;int began=conn_start(ci,now);if(!began)break;if(began>0){open++;half++;}}")
]);

# Auto-install completed single-PKG downloads, keep an install notification history,
# and expose persistent auto-install + clear-history controls in Settings.
edit("src/ui/StoreState.h", [
("    SETTING_REFRESH,\n    SETTING_COUNT", "    SETTING_REFRESH,\n    SETTING_AUTO_INSTALL,\n    SETTING_CLEAR_NOTIFICATIONS,\n    SETTING_COUNT"),
("    bool noticeStays = false;                // the notice stays until it is cleared", "    bool noticeStays = false;                // the notice stays until it is cleared\n    bool autoInstall = false;\n    std::vector<std::string> installedNotifications;"),
("        const std::string text = readFile(data + \"/settings.txt\");", "        const std::string text = readFile(data + \"/settings.txt\");\n        const std::string history = readFile(data + \"/installed-notifications.txt\");\n        for (size_t p = 0; p < history.size();) { size_t e = history.find('\\n', p); if (e == std::string::npos) e = history.size(); if (e > p && installedNotifications.size() < 40) installedNotifications.push_back(history.substr(p, e-p)); p = e + 1; }"),
("                if (name == \"official-art\") officialArt = value != 0;", "                if (name == \"official-art\") officialArt = value != 0;\n                if (name == \"auto-install\") autoInstall = value != 0;"),
("    void saveSettings()\n    {", "    void addInstallNotification(const std::string& name)\n    {\n        std::string label = name.empty() ? \"Package installed\" : name + \" installed\";\n        if (std::find(installedNotifications.begin(), installedNotifications.end(), label) != installedNotifications.end()) return;\n        installedNotifications.insert(installedNotifications.begin(), label);\n        if (installedNotifications.size() > 40) installedNotifications.resize(40);\n        std::string history; for (const auto& item : installedNotifications) history += item + \"\\n\";\n        writeFile(data + \"/installed-notifications.txt\", history);\n        notice = label; noticeStays = false;\n    }\n    void clearInstallNotifications()\n    {\n        installedNotifications.clear();\n        if (!writeFile(data + \"/installed-notifications.txt\", \"\")) notice = \"Could not clear install notifications.\";\n        else notice = \"Installed notifications cleared.\";\n    }\n\n    void saveSettings()\n    {"),
("                            \"\\n\";", "                            \"\\nauto-install=\" + (autoInstall ? \"1\" : \"0\") + \"\\n\";"),
("                case SETTING_REFRESH:\n                    refreshRequest = true;\n                    break;", "                case SETTING_REFRESH:\n                    refreshRequest = true;\n                    break;\n                case SETTING_AUTO_INSTALL:\n                    autoInstall = !autoInstall;\n                    saveSettings();\n                    notice = autoInstall ? \"Auto-install enabled for single-package downloads.\" : \"Auto-install disabled.\";\n                    break;\n                case SETTING_CLEAR_NOTIFICATIONS:\n                    clearInstallNotifications();\n                    break;")
]);
edit("src/ui/StoreView.cpp", [
("const Rect frame = dialog(1160, 788, tr(\"Settings\"));", "const Rect frame = dialog(1160, 900, tr(\"Settings\"));"),
("        { tr(\"Refresh catalogue\"), trMessage(s.status) },", "        { tr(\"Refresh catalogue\"), trMessage(s.status) },\n        { tr(\"Auto-install after download\"), s.autoInstall ? tr(\"On  ·  automatic install queue\") : tr(\"Off\") },\n        { tr(\"Clear installed notifications\"), std::to_string(s.installedNotifications.size()) + \" saved\" },"),
("frame.y + 120.0f + static_cast<float>(i) * 74.0f, width, 62.0f)", "frame.y + 112.0f + static_cast<float>(i) * 72.0f, width, 60.0f)"),
("s.settingsSelected == SETTING_REFRESH    ? tr(\"Refresh now\")", "s.settingsSelected == SETTING_REFRESH    ? tr(\"Refresh now\")\n                                           : s.settingsSelected == SETTING_AUTO_INSTALL ? tr(\"Turn on / off\")\n                                           : s.settingsSelected == SETTING_CLEAR_NOTIFICATIONS ? tr(\"Clear history\")"),
("    r_.text(tr(\"Downloads\"), kSafeX, 224, 46, kText);", "    r_.text(tr(\"Downloads\"), kSafeX, 224, 46, kText);\n    if (!s.installedNotifications.empty()) {\n        const std::string last = s.installedNotifications.front();\n        r_.textFit(std::string(tr(\"INSTALLED\")) + kDot + last, kSafeX + 520.0f, 224, kFontSmall, kAccentBright, 800.0f);\n    }")
]);
edit("src/app/Application.h", [
("    uint64_t installVersion_ = 0;", "    uint64_t installVersion_ = 0;\n    std::set<int> autoInstallSeen_;\n    int autoInstallJob_ = 0;\n    bool autoInstallSubmitted_ = false;\n    std::map<std::string, InstallState> installStates_;")
]);
edit("src/app/Application.cpp", [
("    if (installerReady_) installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);", 
"    if (installerReady_) {\n        installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);\n        for (const auto& pkg : ui.packages) {\n            const std::string key = std::to_string(pkg.jobId) + \":\" + pkg.path;\n            auto previous = installStates_.find(key);\n            if (pkg.jobId > 0 && pkg.state == InstallState::Complete &&\n                (previous == installStates_.end() || previous->second != InstallState::Complete))\n                ui.addInstallNotification(pkg.name);\n            installStates_[key] = pkg.state;\n        }\n    }"),
("    if (downloads_->snapshot(downloadVersion_, ui.jobs)) {\n        ui.hideDeletedJobs();\n    }",
"    if (downloads_->snapshot(downloadVersion_, ui.jobs)) {\n        ui.hideDeletedJobs();\n    }\n    // The normal download workers automatically promote the next queued job as\n    // soon as a slot is free. Auto-install is deliberately serialized separately.\n    if (ui.autoInstall && autoInstallJob_ == 0 && !ui.installPicker && !ui.installLoading && installerReady_) {
        const DownloadRow* nextAutoJob = nullptr;
        for (const auto& job : ui.jobs) {
            if (job.removed || isDiagnosticTorrent(job.url) || autoInstallSeen_.count(job.id)) continue;
            if (!nextAutoJob || job.id < nextAutoJob->id) nextAutoJob = &job;
        }
        // Wait for the earliest selected package to finish. This keeps the
        // explicitly chosen base game ahead of faster optional downloads.
        if (nextAutoJob && nextAutoJob->state == DownloadState::Complete) {
            const auto& job = *nextAutoJob;
            autoInstallSeen_.insert(job.id);
            autoInstallJob_ = job.id;
            autoInstallSubmitted_ = false;
            const std::string dir = validDownloadDir(data_, job.id, job.outputDir) ? job.outputDir : defaultDownloadDir(data_, job.id);
            installer_->scan(job.id, dir);
        } else if (nextAutoJob &&
                   (nextAutoJob->state == DownloadState::Failed || nextAutoJob->state == DownloadState::Cancelled)) {
            // Do not install optional packages if their selected base download failed.
            for (const auto& sibling : ui.jobs)
                if (sibling.gameId == nextAutoJob->gameId) autoInstallSeen_.insert(sibling.id);
        }
    }
    if (autoInstallJob_ > 0 && !ui.installLoading && ui.installJob == autoInstallJob_) {\n        std::vector<const InstallPackage*> ready;\n        bool finished = false;\n        for (const auto& pkg : ui.packages) if (pkg.jobId == autoInstallJob_) {\n            if (pkg.state == InstallState::Complete) finished = true;\n            else if (pkg.state == InstallState::Ready) ready.push_back(&pkg);\n        }\n        if (!autoInstallSubmitted_) {\n            if (ready.size() == 1) {\n                installer_->submit(ready.front()->path);\n                autoInstallSubmitted_ = true;\n                ui.notice = \"Download complete. Installing \" + ready.front()->name + \"…\";\n            } else if (ready.size() > 1) {\n                ui.notice = \"Download complete, but contains multiple PKGs. Open Downloads and choose Install manually.\";\n                autoInstallJob_ = 0;\n            } else if (!ui.installError.empty()) {\n                ui.notice = \"Auto-install could not scan this download: \" + ui.installError;\n                autoInstallJob_ = 0;\n            }\n        } else if (finished) {\n            ui.addInstallNotification(ready.empty() ? \"Package\" : ready.front()->name);\n            autoInstallJob_ = 0;\n            autoInstallSubmitted_ = false;\n        }\n    }")
]);


# Start the installer lazily when the option is enabled, and run each scanned
# package through the existing PS4 installer queue in base-before-patch order.
edit("src/app/Application.h", [
("    bool autoInstallSubmitted_ = false;", "    bool autoInstallSubmitted_ = false;\n    std::string autoInstallTitle_;")
]);
edit("src/app/Application.cpp", [
("    if (installerReady_) {\n        installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);",
 "    if (ui.autoInstall && !installerReady_) installerReady_ = installer_->start();\n    if (installerReady_) {\n        installer_->snapshot(installVersion_, ui.packages, ui.installLoading, ui.installError);"),
("                autoInstallJob_ = job.id;\n                autoInstallSubmitted_ = false;",
 "                autoInstallJob_ = job.id;\n                autoInstallTitle_ = job.title;\n                autoInstallSubmitted_ = false;"),
("""        std::vector<const InstallPackage*> ready;
        bool finished = false;
        for (const auto& pkg : ui.packages) if (pkg.jobId == autoInstallJob_) {
            if (pkg.state == InstallState::Complete) finished = true;
            else if (pkg.state == InstallState::Ready) ready.push_back(&pkg);
        }
        if (!autoInstallSubmitted_) {
            if (ready.size() == 1) {
                installer_->submit(ready.front()->path);
                autoInstallSubmitted_ = true;
                ui.notice = "Download complete. Installing " + ready.front()->name + "…";
            } else if (ready.size() > 1) {
                ui.notice = "Download complete, but contains multiple PKGs. Open Downloads and choose Install manually.";
                autoInstallJob_ = 0;
            } else if (!ui.installError.empty()) {
                ui.notice = "Auto-install could not scan this download: " + ui.installError;
                autoInstallJob_ = 0;
            }
        } else if (finished) {
            ui.addInstallNotification(ready.empty() ? "Package" : ready.front()->name);
            autoInstallJob_ = 0;
            autoInstallSubmitted_ = false;
        }""",
"""        std::vector<const InstallPackage*> ready;
        int packageCount = 0, completeCount = 0;
        bool failed = false;
        for (const auto& pkg : ui.packages) if (pkg.jobId == autoInstallJob_) {
            ++packageCount;
            if (pkg.state == InstallState::Complete) ++completeCount;
            else if (pkg.state == InstallState::Ready) ready.push_back(&pkg);
            else if (pkg.state == InstallState::Error || pkg.state == InstallState::Unavailable) failed = true;
        }
        if (!autoInstallSubmitted_) {
            if (!ready.empty()) {
                std::stable_sort(ready.begin(), ready.end(), [](const InstallPackage* a, const InstallPackage* b) {
                    const auto priority = [](const InstallPackage* p) {
                        if (p->contentType == 0x1a) return 0; // base application
                        if (p->patch) return 1;               // update
                        if (p->contentType == 0x1c) return 2; // add-on / DLC
                        return 3;
                    };
                    return priority(a) < priority(b);
                });
                for (const auto* pkg : ready) installer_->submit(pkg->path);
                autoInstallSubmitted_ = true;
                ui.installSelected = 0;
                ui.installPicker = true; // Show the per-package install queue and progress.
                ui.notice = "Download complete. Queued " + std::to_string(ready.size()) + " package(s) for installation.";
            } else if (packageCount > 0 && completeCount == packageCount) {
                ui.addInstallNotification(autoInstallTitle_);
                autoInstallJob_ = 0;
                autoInstallSubmitted_ = false;
                autoInstallTitle_.clear();
            } else if (failed) {
                ui.notice = "An automatic package installation failed. Retry the failed package in the install queue.";
            } else if (!ui.installError.empty() || packageCount == 0) {
                ui.notice = "Auto-install could not scan this download: " + (ui.installError.empty() ? std::string("No installable PKG was found.") : ui.installError);
                autoInstallJob_ = 0;
            }
        } else if (failed) {
            ui.notice = "An automatic package installation failed. Retry the failed package in the install queue.";
        } else if (packageCount > 0 && completeCount == packageCount) {
            ui.addInstallNotification(autoInstallTitle_);
            autoInstallJob_ = 0;
            autoInstallSubmitted_ = false;
            autoInstallTitle_.clear();
        }""")
]);


# Persist the auto-install preference alongside the existing settings.
edit("src/ui/StoreState.h", [
("""                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\n";""",
 """                                 "\\nofficial-art=" + (officialArt ? "1" : "0") + "\\ndebrid=" + std::to_string(debrid) +
                                 "\\nauto-install=" + (autoInstall ? "1" : "0") + "\\n";""")
]);


# PKG-Store visual refresh: a wider, calmer 5x2 discovery shelf, richer violet/ice
# accents, and explicit external-drive labels. The upstream already validates USB
# mount points and writable destinations before changing the persistent download path.
edit("src/ui/Theme.h", [
("constexpr Color kMuted = Color::hex(0xc8bddb);","constexpr Color kMuted = Color::hex(0xb8b1d0);"),
("constexpr Color kDim = Color::hex(0x827493);","constexpr Color kDim = Color::hex(0x77718f);"),
("constexpr Color kAccent = Color::hex(0x9b5cff);","constexpr Color kAccent = Color::hex(0x9257ff);"),
("constexpr Color kAccentBright = Color::hex(0xc49aff);","constexpr Color kAccentBright = Color::hex(0x72e4ff);"),
("constexpr Color kGlow = Color(0.48f, 0.20f, 0.88f);","constexpr Color kGlow = Color(0.34f, 0.12f, 0.72f);"),
("constexpr Color kPanel = Color(0.055f, 0.025f, 0.095f, 0.97f);","constexpr Color kPanel = Color(0.035f, 0.025f, 0.085f, 0.98f);"),
("constexpr int kGridColumns = 6;","constexpr int kGridColumns = 5;"),
("constexpr int kGridRows = 2;","constexpr int kGridRows = 2;"),
("constexpr float kCardW = 252.0f;","constexpr float kCardW = 290.0f;"),
("constexpr float kCardH = 246.0f;","constexpr float kCardH = 246.0f;"),
("constexpr float kCardGapX = 24.0f;","constexpr float kCardGapX = 34.0f;"),
("constexpr float kCardPitchY = 278.0f;","constexpr float kCardPitchY = 282.0f;"),
("constexpr float kGridTop = 370.0f;","constexpr float kGridTop = 370.0f;"),
("constexpr float kFocusSpeed = 16.0f;","constexpr float kFocusSpeed = 12.5f;"),
("constexpr float kScrollSpeed = 12.0f;","constexpr float kScrollSpeed = 9.0f;"),
("constexpr float kFadeSpeed = 9.0f;","constexpr float kFadeSpeed = 8.0f;")
]);
edit("src/ui/StoreState.h", [
("static constexpr int kGridColumns = 6;","static constexpr int kGridColumns = 5;"),
("static constexpr int kGridPage = 12;","static constexpr int kGridPage = 10;"),
("""    std::string downloadLocationName() const {
        return downloadBase==data?"Internal storage":englishText(downloadBase,"Selected folder");
    }""",
"""    std::string downloadLocationName() const {
        if (downloadBase == data || downloadBase == "/data") return "Internal storage";
        if (downloadBase.compare(0, 8, "/mnt/usb") == 0 && downloadBase.size() > 8)
            return "USB external drive " + downloadBase.substr(8, 1);
        return englishText(downloadBase, "Selected folder");
    }"""),
('folderChoices.push_back({"USB "+std::to_string(port),path});','folderChoices.push_back({"USB "+std::to_string(port)+"  ·  External drive",path});')
]);
edit("src/ui/StoreView.cpp", [
('r_.textFit(tr("New downloads will use this location. Existing jobs stay where they are."), x, frame.y + 120.0f,\n               kFontSmall, kMuted, width);',
 'r_.textFit(tr("Choose internal storage or a connected USB drive. New downloads use this folder; existing jobs stay put."), x, frame.y + 120.0f,\n               kFontSmall, kMuted, width);'),
('r_.textFit(s.browseFolder, x, frame.y + 684, kFontBody, kDim, width);',
 'r_.textFit(s.browseFolder, x, frame.y + 684, kFontBody, kAccentBright, width);'),
('const Rect frame = dialog(1100, 840, tr("Choose download location"));',
 'const Rect frame = dialog(1100, 840, tr("Choose download destination"));')
]);
edit("tools/build_icons.py", [
("top, bottom = (9, 4, 18), (42, 15, 72)","top, bottom = (5, 7, 22), (48, 18, 88)"),
("    image.alpha_composite(bag, (87, 22))",
"""    image.alpha_composite(bag, (87, 22))
    # A slimmer neon frame and ice-blue orbit make this revision distinct
    # from the previous violet shopping-bag mark.
    frame = ImageDraw.Draw(image)
    frame.rounded_rectangle((26, 20, 486, 486), radius=76, outline=(158, 112, 255, 150), width=4)
    frame.arc((70, 66, 442, 438), 205, 326, fill=(92, 220, 255, 155), width=5)
    frame.polygon([(410, 82), (418, 100), (436, 108), (418, 116), (410, 134), (402, 116), (384, 108), (402, 100)],
                  fill=(176, 242, 255, 225))""")
]);

edit("src/ui/StoreView.cpp", [
("kSafeX + static_cast<float>(column) * (kCardW + kCardGapX)",
 "kSafeX + 71.0f + static_cast<float>(column) * (kCardW + kCardGapX)")
]);

edit("src/ui/StoreState.h", [
("enum Tab { TAB_ALL = 0, TAB_FAVORITES = 1, TAB_RECENT = 2, TAB_DOWNLOADS = 3 };",
 "enum Tab { TAB_ALL = 0, TAB_FAVORITES = 1, TAB_RECENT = 2, TAB_DOWNLOADS = 3, TAB_LIBRARY = 4 };"),
("#include <dirent.h>", "#include <dirent.h>\n#include <sys/stat.h>"),
("    std::vector<DownloadRow> jobs;",
 """    struct LibraryApp { std::string titleId, title, version, category, appPath, iconPath; };
    std::vector<LibraryApp> libraryApps;
    int librarySelected = 0;
    bool libraryRefreshRequest = false, libraryDeleteConfirm = false;
    bool libraryDeleteRequest = false, libraryExportRequest = false;
    std::vector<DownloadRow> jobs;"""),
("        filter();\n    }\n\n    // One source writes the title ID into its titles;",
 """        scanInstalledApps();
        filter();
    }

    static uint32_t sfoU32(const std::string& b, size_t p) {
        if (p + 4 > b.size()) return 0;
        return uint32_t((unsigned char)b[p]) | (uint32_t((unsigned char)b[p+1]) << 8) |
               (uint32_t((unsigned char)b[p+2]) << 16) | (uint32_t((unsigned char)b[p+3]) << 24);
    }
    static std::string sfoText(const std::string& b, const char* key) {
        if (b.size() < 20 || b.compare(0, 4, "\\0PSF", 4) != 0) return {};
        const uint32_t kt=sfoU32(b,8), dt=sfoU32(b,12), n=sfoU32(b,16);
        if (n > 4096 || kt >= b.size() || dt >= b.size()) return {};
        for (uint32_t i=0;i<n;i++) {
            const size_t e=20+size_t(i)*16; if(e+16>b.size()) break;
            const uint16_t ko=uint16_t((unsigned char)b[e]) | (uint16_t((unsigned char)b[e+1])<<8);
            const uint32_t len=sfoU32(b,e+4), vo=sfoU32(b,e+12);
            const size_t kp=size_t(kt)+ko, vp=size_t(dt)+vo;
            if(kp>=b.size()||vp>b.size()||len>b.size()-vp) continue;
            const size_t ke=b.find('\\0',kp); if(ke==std::string::npos||ke-kp>128||b.compare(kp,ke-kp,key)!=0) continue;
            size_t z=0; while(z<len&&b[vp+z]!='\\0') ++z;
            if(z>512) return {};\n            return b.substr(vp,z);
        }
        return {};
    }
    void scanInstalledApps() {
        libraryApps.clear();
#ifndef PORTAL_HOST
        const char* roots[]={"/user/app","/mnt/ext0/user/app","/mnt/ext1/user/app"};
        std::set<std::string> seen;
        for(const char* root:roots) {
            DIR* d=opendir(root); if(!d) continue;
            while(auto* ent=readdir(d)) {
                const std::string id=ent->d_name;
                if(id=="."||id==".."||id.size()!=9||
                   id.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")!=std::string::npos||
                   !seen.insert(id).second) continue;
                const std::string path=std::string(root)+"/"+id;
                struct stat st={}; if(stat(path.c_str(),&st)||!S_ISDIR(st.st_mode)) continue;
                std::string sfo=readFile(path+"/sce_sys/param.sfo");
                if(sfo.empty()) sfo=readFile("/user/appmeta/"+id+"/param.sfo");
                LibraryApp app; app.titleId=id; app.title=sfoText(sfo,"TITLE");
                app.version=sfoText(sfo,"APP_VER"); app.category=sfoText(sfo,"CATEGORY");
                if(app.title.empty()) app.title=id;
                app.appPath=path; app.iconPath="/user/appmeta/"+id+"/icon0.png";
                if(access(app.iconPath.c_str(),R_OK)!=0) app.iconPath=path+"/sce_sys/icon0.png";
                libraryApps.push_back(std::move(app));
            }
            closedir(d);
        }
        std::sort(libraryApps.begin(),libraryApps.end(),[](const LibraryApp&a,const LibraryApp&b){return lower(a.title)<lower(b.title);});
#endif
        librarySelected=std::max(0,std::min(librarySelected,int(libraryApps.size())-1));
    }

    // One source writes the title ID into its titles;"""),
("return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings || sourceFilterPicker || sortPicker || debridPicker || downloadLocationPicker || installPicker || trailerOpen || screenshotOpen || versionPicker ||",
 "return workerStarting || confirmWorkerRemoval || removeMenu || workerMenu || settings || sourceFilterPicker || sortPicker || debridPicker || downloadLocationPicker || installPicker || trailerOpen || screenshotOpen || versionPicker || libraryDeleteConfirm ||"),
("        if (tab == TAB_DOWNLOADS) {",
 """        if (libraryDeleteConfirm) {
            if (a == BACK) libraryDeleteConfirm=false;
            else if (a==UP||a==DOWN) menuChoice=1-menuChoice;
            else if (a==CONFIRM) {
                if(menuChoice==1) {
                    if(librarySelected>=0&&librarySelected<int(libraryApps.size())&&libraryApps[librarySelected].kind=="PKG") libraryDeletePkgRequest=true;
                    else libraryDeleteRequest=true;
                }
                libraryDeleteConfirm=false;
            }
            return;
        }
        if (tab == TAB_LIBRARY) {
            if(a==BACK){tab=TAB_ALL;return;}
            if(a==UP) librarySelected=std::max(0,librarySelected-1);
            if(a==DOWN) librarySelected=std::min(std::max(0,int(libraryApps.size())-1),librarySelected+1);
            if(a==MANAGE) libraryRefreshRequest=true;
            if(a==SEARCH&&!libraryApps.empty()){libraryDeleteConfirm=true;menuChoice=0;}
            if(a==FAVORITE&&!libraryApps.empty())libraryExportRequest=true;
            if(a==TAB_PREV||a==TAB_NEXT)tab=(tab+(a==TAB_NEXT?1:4))%5;
            return;
        }
        if (tab == TAB_DOWNLOADS) {"""),
("tab = a == TAB_NEXT ? TAB_ALL : TAB_RECENT;", "tab = (tab + (a == TAB_NEXT ? 1 : 4)) % 5;"),
("tab = (tab + (a == TAB_NEXT ? 1 : 3)) % 4;", "tab = (tab + (a == TAB_NEXT ? 1 : 4)) % 5;")
]);

edit("src/ui/StoreView.h", [
("    void drawDownloads(StoreState& s);", "    void drawDownloads(StoreState& s);\n    void drawLibrary(StoreState& s);"),
("    Texture logo_;", "    Texture logo_;\n    std::map<std::string, Texture> libraryIcons_;")
]);

edit("src/ui/StoreView.cpp", [
('const char* const kTabs[] = { "All games", "Favorites", "2024 & newer", "Downloads" };',
 'const char* const kTabs[] = { "Discover", "Saved", "New releases", "Downloads", "Library" };'),
('const char* const kCollections[] = { "ALL GAMES", "FAVORITES", "2024 & NEWER", "DOWNLOADS" };',
 'const char* const kCollections[] = { "DISCOVER", "SAVED", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };'),
("    for (int i = 0; i < 4; ++i) {", "    for (int i = 0; i < 5; ++i) {"),
("kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f", "kTabFirstX + 4.0f * kTabPitch + kTabWidth + 22.0f"),
("""    const bool queue = s.tab == TAB_DOWNLOADS;
    drawTabBar(s);
    if (queue) {
        drawDownloads(s);
    } else {
        drawFocusedGame(s);
        drawGrid(s);
        drawCatalogueHints(s);
    }

    gamePage_.set(!queue && s.detail && s.current() ? 1.0f : 0.0f);""",
 """    const bool queue = s.tab == TAB_DOWNLOADS;
    const bool library = s.tab == TAB_LIBRARY;
    drawTabBar(s);
    if (queue) drawDownloads(s);
    else if (library) drawLibrary(s);
    else { drawFocusedGame(s); drawGrid(s); drawCatalogueHints(s); }

    gamePage_.set(!queue && !library && s.detail && s.current() ? 1.0f : 0.0f);"""),
("    if (page > 0.01f && !queue && s.current()) {", "    if (page > 0.01f && !queue && !library && s.current()) {"),
("(s.trailerOpen ? 2048u : 0u) | (s.screenshotOpen ? 4096u : 0u) | (s.versionPicker ? 8192u : 0u);",
 "(s.trailerOpen ? 2048u : 0u) | (s.screenshotOpen ? 4096u : 0u) | (s.versionPicker ? 8192u : 0u) | (s.libraryDeleteConfirm ? 16384u : 0u);"),
("        if (s.workerStarting) {",
 """        if (s.libraryDeleteConfirm) {
            const Rect frame = dialog(900, 390, "Uninstall this application?");
            const auto& app=s.libraryApps[std::min(s.librarySelected,std::max(0,int(s.libraryApps.size())-1))];
            r_.textFit(app.title+"  ·  "+app.titleId,frame.x+56,frame.y+150,kFontBody,kText,frame.w-112);
            r_.textFit("Uses the PS4 application manager. Saved data is not included.",frame.x+56,frame.y+205,kFontSmall,kMuted,frame.w-112);
            option(box(frame.x+56,frame.y+250,frame.w-112,54),"Keep installed",kFontBody,s.menuChoice==0);
            option(box(frame.x+56,frame.y+312,frame.w-112,54),"Uninstall app",kFontBody,s.menuChoice==1);
            dialogHints(frame, {{{Key::Cross},tr("Select")},{{Key::Circle},tr("Back")}});
        } else if (s.workerStarting) {"""),
('r_.text("NULL_store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);',
 'r_.text("PKG-Store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);')
]);

edit("src/ui/StoreState.h", [("#include <sys/stat.h>", "#include <sys/stat.h>\n#include <unistd.h>")]);

edit("src/ui/StoreView.cpp", [
("// -- Dialogs ---------------------------------------------------------------------", "\nvoid StoreView::drawLibrary(StoreState& s)\n{\n    r_.text(\"Your Library\", kSafeX, 224, 46, kText);\n    r_.text(std::to_string(s.libraryApps.size()) + \" installed applications\" + kDot + \"PS4 title metadata\",\n            kSafeX, 262, kFontSmall, kAccentBright);\n    const int count = static_cast<int>(s.libraryApps.size());\n    if (!count) {\n        r_.textCentered(\"No user-installed apps found\", kScreenW * 0.5f, 540, kFontTitle, kText);\n        r_.textCentered(\"Press L3 to rescan the PS4 application folders.\", kScreenW * 0.5f, 592, kFontBody, kMuted);\n    }\n    const int first = (s.librarySelected / 5) * 5;\n    for (int i = first; i < std::min(first + 5, count); ++i) {\n        const auto& app = s.libraryApps[i];\n        const Rect row(kSafeX, 292.0f + float(i - first) * 132.0f, kContentW, 116.0f);\n        ui::surface(r_, row, kRowRadius, i == s.librarySelected);\n        if (i == s.librarySelected) ui::selectionReflection(r_, row, kRowRadius, reflection_, 1.0f);\n        const Rect iconBox(row.x + 18.0f, row.y + 10.0f, 96.0f, 96.0f);\n        auto found = libraryIcons_.find(app.titleId);\n        if (found == libraryIcons_.end() && !app.iconPath.empty()) {\n            Image image;\n            if (image.load(app.iconPath, 128)) {\n                Texture texture;\n                if (texture.create(r_.backend(), image))\n                    found = libraryIcons_.emplace(app.titleId, std::move(texture)).first;\n            }\n        }\n        if (found != libraryIcons_.end() && found->second.valid())\n            r_.imageCover(found->second, iconBox);\n        else {\n            r_.roundedRect(iconBox, 12.0f, kAccent.withAlpha(0.25f));\n            r_.textCentered(app.titleId.substr(0, 4), iconBox.x + iconBox.w * 0.5f,\n                            ui::baseline(r_, iconBox.y + iconBox.h * 0.5f, kFontLabel), kFontLabel, kAccentBright);\n        }\n        const float x = row.x + 138.0f;\n        r_.textFit(app.title, x, row.y + 43.0f, 29, kText, row.w - 180.0f);\n        const std::string facts = app.titleId + kDot + \"v\" + (app.version.empty() ? \"unknown\" : app.version) +\n                                  kDot + (app.category.empty() ? \"Installed app\" : app.category);\n        r_.textFit(facts, x, row.y + 78.0f, kFontSmall, kMuted, row.w - 180.0f);\n        r_.textFit(app.appPath, x, row.y + 101.0f, 16, kDim, row.w - 180.0f);\n    }\n    ui::hintsUntil(r_, kContentRight, kHintTop,\n        {{{Key::L3}, \"Refresh\"}, {{Key::Triangle}, \"Uninstall\"},\n         {{Key::Square}, \"Export PKG\"}, {{Key::Circle}, \"Back\"}}, kKeySize);\n}\n\n" + "// -- Dialogs ---------------------------------------------------------------------")
]);

# Complete the five-tab labels after the earlier store-branding pass has renamed
# the first four tabs. Keep the current icon asset untouched from this point on.
edit("src/ui/StoreView.cpp", [
('const char* const kTabs[] = { "Discover", "Saved", "New releases", "Downloads" };',
 'const char* const kTabs[] = { "Discover", "Saved", "New releases", "Downloads", "Library" };'),
('const char* const kCollections[] = { "DISCOVER", "SAVED", "NEW RELEASES", "DOWNLOADS" };',
 'const char* const kCollections[] = { "DISCOVER", "SAVED", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };')
]);

edit("src/app/Application.cpp", [
("""bool checkDownloadLocation(const std::string& data, const std::string& base, std::string& why)
{""",
 """bool checkDownloadLocation(const std::string& data, const std::string& base, std::string& why);

bool uninstallLibraryTitle(const std::string& titleId, std::string& error)
{
    if (titleId.size()!=9 || titleId.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")!=std::string::npos) {
        error="Invalid application title ID."; return false;
    }
    int module=sceKernelLoadStartModule("libSceAppInstUtil.sprx",0,nullptr,0,nullptr,nullptr);
    if(module<0){error="PS4 AppInstUtil service unavailable (code "+std::to_string(module)+").";return false;}
    void *initSymbol=nullptr,*uninstallSymbol=nullptr,*termSymbol=nullptr;
    if(sceKernelDlsym(module,"sceAppInstUtilInitialize",&initSymbol)<0 ||
       sceKernelDlsym(module,"sceAppInstUtilAppUnInstall",&uninstallSymbol)<0){
        error="This firmware does not expose the PS4 uninstall service.";return false;
    }
    using InitFn=int(*)(); using UninstallFn=int(*)(const char*); using TermFn=int(*)();
    int initialized=reinterpret_cast<InitFn>(initSymbol)();
    if(initialized<0){error="Could not initialize PS4 AppInstUtil (code "+std::to_string(initialized)+").";return false;}
    int result=reinterpret_cast<UninstallFn>(uninstallSymbol)(titleId.c_str());
    if(sceKernelDlsym(module,"sceAppInstUtilTerminate",&termSymbol)==0&&termSymbol)
        reinterpret_cast<TermFn>(termSymbol)();
    if(result<0){error="PS4 rejected the uninstall request (code "+std::to_string(result)+").";return false;}
    return true;
}

bool exportLibraryPackage(const StoreState& ui,const StoreState::LibraryApp& app,std::string& error)
{
    if(!checkDownloadLocation(ui.data,ui.downloadBase,error))return false;
    std::string source;
    for(const auto& job:ui.jobs){
        if(job.state!=DownloadState::Complete)continue;
        std::string scanError;
        const auto packages=scanPackages(ui.data,job.id,job.outputDir,scanError);
        for(const auto& pkg:packages)if(pkg.titleId==app.titleId){source=pkg.path;break;}
        if(!source.empty())break;
    }
    if(source.empty()){
        error="The PS4 does not retain the original PKG after installation. Download the matching PKG first, then export it here.";
        return false;
    }
    const std::string folder=ui.downloadBase+"/exports";
    if(mkdir(folder.c_str(),0777)&&errno!=EEXIST){error="Could not create export folder (errno "+std::to_string(errno)+").";return false;}
    const std::string destination=folder+"/"+app.titleId+".pkg";
    if(source==destination){error="The package is already in the export folder.";return true;}
    int in=open(source.c_str(),O_RDONLY);if(in<0){error="Could not open the downloaded PKG.";return false;}
    int out=open(destination.c_str(),O_WRONLY|O_CREAT|O_TRUNC,0644);
    if(out<0){close(in);error="Could not create the export on the selected drive.";return false;}
    char buffer[1024*1024];bool ok=true;
    for(;;){
        ssize_t n=read(in,buffer,sizeof(buffer));if(n==0)break;
        if(n<0){if(errno==EINTR)continue;ok=false;break;}
        ssize_t offset=0;
        while(offset<n){ssize_t wrote=write(out,buffer+offset,static_cast<size_t>(n-offset));
            if(wrote<0&&errno==EINTR)continue;\n            if(wrote<=0){ok=false;break;}\n            offset+=wrote;}
        if(!ok)break;
    }
    if(fsync(out)!=0)ok=false;\n    int saved=errno;\n    close(in);close(out);
    if(!ok){unlink(destination.c_str());error="PKG export failed (errno "+std::to_string(saved)+").";return false;}
    error="Exported "+app.titleId+".pkg to "+destination;return true;
}

bool checkDownloadLocation(const std::string& data, const std::string& base, std::string& why)
{"""),
("""    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }""",
 """    if(ui.libraryRefreshRequest){
        ui.libraryRefreshRequest=false;ui.scanInstalledApps();
        ui.notice="Library refreshed: "+std::to_string(ui.libraryApps.size())+" apps found.";
    }
    if(ui.libraryDeleteRequest){
        ui.libraryDeleteRequest=false;
        if(ui.librarySelected>=0&&ui.librarySelected<int(ui.libraryApps.size())){
            const auto app=ui.libraryApps[ui.librarySelected];std::string error;
            if(uninstallLibraryTitle(app.titleId,error)){
                ui.notice="Uninstall requested for "+app.title+".";
                ui.scanInstalledApps();
            }else ui.notice=error;
        }
    }
    if(ui.libraryExportRequest){
        ui.libraryExportRequest=false;
        if(ui.librarySelected>=0&&ui.librarySelected<int(ui.libraryApps.size())){
            std::string error;exportLibraryPackage(ui,ui.libraryApps[ui.librarySelected],error);ui.notice=error;
        }
    }

    if (ui.refreshRequest) {
        ui.refreshRequest = false;
        refresh_->start(ui.sourceFilter, true);
        ui.notice = "Refreshing the catalogue.";
    }""")
]);


# Return from Library to a catalogue collection with its own filter applied.
edit("src/ui/StoreState.h", [
("if(a==BACK){tab=TAB_ALL;return;}", "if(a==BACK){tab=TAB_ALL;filter();return;}"),
("if(a==TAB_PREV||a==TAB_NEXT)tab=(tab+(a==TAB_NEXT?1:4))%5;",
 "if(a==TAB_PREV||a==TAB_NEXT){tab=(tab+(a==TAB_NEXT?1:4))%5;if(tab<=TAB_RECENT)filter();}")
]);

edit("src/app/Application.cpp", [
("char buffer[1024*1024];bool ok=true;", "char buffer[64*1024];bool ok=true;")
]);
