#!/usr/bin/env python3
"""Remove the Saved navigation tab and add PS4 user/firmware identity to the header."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def rep(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit("Missing profile-header patch anchor: " + label)
    p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("Applied", label)

# Remove Saved from navigation while retaining the underlying favorites feature/data.
rep("src/ui/StoreState.h",
    "enum Tab { TAB_ALL = 0, TAB_FAVORITES = 1, TAB_RECENT = 2, TAB_DOWNLOADS = 3, TAB_LIBRARY = 4 };",
    "enum Tab { TAB_ALL = 0, TAB_RECENT = 1, TAB_DOWNLOADS = 2, TAB_LIBRARY = 3, TAB_FAVORITES = 4 };",
    "four-tab navigation indices")
p = root / "src/ui/StoreState.h"
s = p.read_text(encoding="utf-8")
s = s.replace("))%5;", "))%4;")
s = s.replace(")) % 5;", ")) % 4;")
s = s.replace(") % 5;", ") % 4;")
p.write_text(s, encoding="utf-8", newline="\n")

rep("src/ui/StoreView.cpp",
    'const char* const kTabs[] = { "Discover", "Saved", "New releases", "Downloads", "Library" };',
    'const char* const kTabs[] = { "Discover", "New releases", "Downloads", "Library" };',
    "remove Saved tab label")
rep("src/ui/StoreView.cpp",
    'const char* const kCollections[] = { "DISCOVER", "SAVED", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };',
    'const char* const kCollections[] = { "DISCOVER", "NEW RELEASES", "DOWNLOADS", "LIBRARY" };',
    "four collection labels")
rep("src/ui/StoreView.cpp", "for (int i = 0; i < 5; ++i) {", "for (int i = 0; i < 4; ++i) {", "four visible tabs")
rep("src/ui/StoreView.cpp",
    "kTabFirstX + 4.0f * kTabPitch + kTabWidth + 22.0f",
    "kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f",
    "right tab control position")
rep("src/ui/StoreView.cpp",
    "ui::key(r_, Key::R1, kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f, centerY - kKeySize * 0.5f, kKeySize);",
    "ui::key(r_, Key::R2, kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f, centerY - kKeySize * 0.5f, kKeySize);",
    "R2 tab overlay hint")

# Put tab navigation on R2; R1 remains available for the next catalogue page.
rep("src/app/Application.cpp",
    "{ BtnL3, MANAGE }, { BtnR1, TAB_NEXT },    { BtnTouchpad, SORT },   { BtnL2, PAGE_PREV },    { BtnR2, PAGE_NEXT },",
    "{ BtnL3, MANAGE }, { BtnR2, TAB_NEXT },    { BtnTouchpad, SORT },   { BtnL2, PAGE_PREV },    { BtnR1, PAGE_NEXT },",
    "R2 tab navigation and R1 page navigation")

# PS4 profile data and firmware information.
rep("src/ui/StoreState.h",
    "    bool refreshing = false;",
    "    bool refreshing = false;\n    std::string profileName = \"PS4 User\", profileInitials = \"PS\", firmwareVersion = \"Firmware unavailable\";\n    int profileColor = 0;",
    "profile and firmware fields")

# Populate the current logged-in user's real name and user color through UserService.
# The avatar badge uses the user's initials and PS4 profile color; no fake remote avatar is shown.
rep("src/app/Application.cpp", "#include <cerrno>", "#include <cerrno>\n#include <cctype>", "character case conversion include")
rep("src/app/Application.cpp",
    "    ui_ = std::make_unique<StoreState>(kAssets, data_);",
    """    ui_ = std::make_unique<StoreState>(kAssets, data_);
    {
        OrbisKernelSwVersion sw{};
        sw.Size = sizeof(sw);
        if (sceKernelGetSystemSwVersion(&sw) == 0 && sw.VersionString[0]) {
            ui_->firmwareVersion = sw.VersionString;
            while (!ui_->firmwareVersion.empty() && ui_->firmwareVersion.front() == ' ')
                ui_->firmwareVersion.erase(ui_->firmwareVersion.begin());
        }
        const int userModule = sceKernelLoadStartModule("libSceUserService.sprx", 0, nullptr, 0, nullptr, nullptr);
        if (userModule >= 0) {
            void *initSym = nullptr, *initialSym = nullptr, *nameSym = nullptr, *colorSym = nullptr, *termSym = nullptr;
            const bool haveInit = sceKernelDlsym(userModule, "sceUserServiceInitialize", &initSym) == 0 && initSym;
            const bool haveInitial = sceKernelDlsym(userModule, "sceUserServiceGetInitialUser", &initialSym) == 0 && initialSym;
            const bool haveName = sceKernelDlsym(userModule, "sceUserServiceGetUserName", &nameSym) == 0 && nameSym;
            sceKernelDlsym(userModule, "sceUserServiceGetUserColor", &colorSym);
            sceKernelDlsym(userModule, "sceUserServiceTerminate", &termSym);
            using InitFn = int(*)(void*);
            using InitialFn = int(*)(int*);
            using NameFn = int(*)(int, char*, size_t);
            using ColorFn = int(*)(int, int*);
            using TermFn = int(*)();
            bool initialized = haveInit && (reinterpret_cast<InitFn>(initSym)(nullptr) == 0);
            int userId = -1;
            if (haveInitial && reinterpret_cast<InitialFn>(initialSym)(&userId) == 0 && userId >= 0 && haveName) {
                char name[17] = {};
                if (reinterpret_cast<NameFn>(nameSym)(userId, name, sizeof(name)) == 0 && name[0]) {
                    ui_->profileName = name;
                    std::string initials;
                    for (size_t i = 0; i < ui_->profileName.size() && initials.size() < 2; ++i) {
                        if (i == 0 || ui_->profileName[i - 1] == ' ')
                            initials.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(ui_->profileName[i]))));
                    }
                    if (initials.empty()) initials = ui_->profileName.substr(0, 1);
                    ui_->profileInitials = initials;
                }
                if (colorSym) reinterpret_cast<ColorFn>(colorSym)(userId, &ui_->profileColor);
            }
            if (initialized && termSym) reinterpret_cast<TermFn>(termSym)();
        }
    }""",
    "read PS4 user and firmware")
# Add the profile badge and firmware line at the right of the top bar.
rep("src/ui/StoreView.cpp",
    'r_.text("PKG-Store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);',
    """r_.text("PKG-Store", kSafeX + 62.0f, ui::baseline(r_, centerY, 30), 30, kText);
    const float profileX = kContentRight - 286.0f;
    const Color profileColors[] = { Color::hex(0x4e8cff), Color::hex(0xff626f), Color::hex(0x54c98b), Color::hex(0xe477bd) };
    const Color profileColor = profileColors[std::max(0, std::min(3, s.profileColor))];
    r_.roundedRect(box(profileX, centerY - 22.0f, 44.0f, 44.0f), 22.0f, profileColor);
    r_.textCentered(s.profileInitials, profileX + 22.0f, ui::baseline(r_, centerY, 17), 17, Color::hex(0xffffff));
    r_.textFit(s.profileName, profileX + 56.0f, centerY - 2.0f, 20, kText, 220.0f);
    r_.textFit("PS4  ·  FW " + s.firmwareVersion, profileX + 56.0f, centerY + 20.0f, 15, kMuted, 220.0f);""",
    "profile and firmware header")
