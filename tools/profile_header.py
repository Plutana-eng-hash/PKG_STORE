#!/usr/bin/env python3
"""Remove the Saved navigation tab and load the real PS4 account avatar in the header."""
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
    "ui::key(r_, Key::R1, kTabFirstX + 3.0f * kTabPitch + kTabWidth + 22.0f, centerY - kKeySize * 0.5f, kKeySize);",
    "R1 bumper tab overlay hint")

rep("src/ui/StoreView.cpp",
    "ui::key(r_, Key::L1, kTabFirstX - 64.0f, centerY - kKeySize * 0.5f, kKeySize);",
    "ui::key(r_, Key::L1, kTabFirstX - 64.0f, centerY - kKeySize * 0.5f, kKeySize);",
    "L1 bumper tab overlay hint")

# Bumpers switch tabs; triggers page through the active catalogue (especially Discover).
rep("src/app/Application.cpp",
    "{ BtnL3, MANAGE }, { BtnR1, TAB_NEXT },    { BtnTouchpad, SORT },   { BtnL2, PAGE_PREV },    { BtnR2, PAGE_NEXT },",
    "{ BtnL3, MANAGE }, { BtnL1, TAB_PREV }, { BtnR1, TAB_NEXT }, { BtnTouchpad, SORT }, { BtnL2, PAGE_PREV }, { BtnR2, PAGE_NEXT },",
    "L1/R1 bumper tab navigation and L2/R2 trigger page navigation")

# PS4 profile data and firmware information.
rep("src/ui/StoreState.h",
    "    bool refreshing = false;",
    """    bool refreshing = false;
    std::string profileInitials = "P", firmwareVersion = "Firmware unavailable";
    std::string profileAvatarDirectory;
    int profileColor = 0;""",
    "profile and firmware fields")

# Populate the current logged-in user's identity and resolve the actual cached PS4 avatar PNG.
rep("src/app/Application.cpp", "#include <cerrno>", "#include <cerrno>\n#include <cctype>\n#include <cstdio>", "avatar path and initials includes")
rep("src/app/Application.cpp",
    "    ui_ = std::make_unique<StoreState>(kAssets, data_, profileData, localUserId, profileName);",
    """    ui_ = std::make_unique<StoreState>(kAssets, data_, profileData, localUserId, profileName);
    {
        std::string initials;
        bool atWordStart = true;
        for (size_t i = 0; i < ui_->profileName.size();) {
            const unsigned char lead = static_cast<unsigned char>(ui_->profileName[i]);
            size_t bytes = lead < 0x80 ? 1 : (lead < 0xE0 ? 2 : (lead < 0xF0 ? 3 : 4));
            bytes = std::min(bytes, ui_->profileName.size() - i);
            if (bytes == 1 && std::isspace(lead)) {
                atWordStart = true;
            } else {
                if (atWordStart && initials.size() < 8) {
                    if (bytes == 1)
                        initials.push_back(static_cast<char>(std::toupper(lead)));
                    else
                        initials.append(ui_->profileName, i, bytes);
                }
                atWordStart = false;
            }
            i += bytes;
            if (initials.size() >= 2 && initials.find_first_of("\\x80\\x81\\x82\\x83") == std::string::npos) break;
        }
        ui_->profileInitials = initials.empty() ? "P" : initials;
        char avatarDirectory[160] = {};
        std::snprintf(avatarDirectory, sizeof(avatarDirectory),
                      "/system_data/priv/cache/profile/0x%08x",
                      static_cast<unsigned int>(std::max(0, localUserId)));
        ui_->profileAvatarDirectory = avatarDirectory;
        OrbisUserServiceUserColor userColor = ORBIS_USER_SERVICE_USER_COLOR_BLUE;
        if (localUserId > 0 && sceUserServiceGetUserColor(localUserId, &userColor) == 0)
            ui_->profileColor = static_cast<int>(userColor);
        OrbisKernelSwVersion sw{};
        sw.Size = sizeof(sw);
        if (sceKernelGetSystemSwVersion(&sw) == 0 && sw.VersionString[0]) {
            ui_->firmwareVersion = sw.VersionString;
            while (!ui_->firmwareVersion.empty() && ui_->firmwareVersion.front() == ' ')
                ui_->firmwareVersion.erase(ui_->firmwareVersion.begin());
        }
    }""",
    "read firmware and prepare active-user badge")
rep("src/ui/StoreView.cpp",
    "    r_.roundedRect(avatar, 24.0f, kAccent);",
    """    if (!profileAvatarLoaded_ && !s.profileAvatarDirectory.empty()) {
        Image profileImage;
        const std::string candidates[] = {
            s.profileAvatarDirectory + "/avatar.png",
            s.profileAvatarDirectory + "/avatar440.png",
            s.profileAvatarDirectory + "/picture.png"
        };
        for (const auto& candidate : candidates) {
            if (profileImage.load(candidate, 128)) {
                profileImage.roundCorners(24.0f);
                profileAvatar_.create(r_.backend(), profileImage, true);
                break;
            }
        }
        profileAvatarLoaded_ = true;
    }
    const Color avatarColors[] = { Color::hex(0x4e8cff), Color::hex(0xff626f), Color::hex(0x54c98b), Color::hex(0xe477bd) };
    const Color avatarColor = avatarColors[std::max(0, std::min(3, s.profileColor))];
    r_.roundedRect(avatar, 24.0f, avatarColor);
    if (profileAvatar_.valid()) {
        r_.imageCover(profileAvatar_, avatar);
    } else {
        r_.textCentered(s.profileInitials, avatar.x + avatar.w * 0.5f,
                        ui::baseline(r_, centerY, 24), 24, kInk);
    }
    r_.roundedOutline(avatar, 24.0f, 2.0f, kAccentBright);""",
    "load and draw the actual PS4 avatar image")

rep("src/ui/StoreView.h",
    "    Texture logo_;",
    "    Texture logo_;\n    Texture profileAvatar_;\n    bool profileAvatarLoaded_ = false;",
    "cache the real PS4 profile image");

# Add firmware beneath the active-user name in the existing PS4 profile header.
rep("src/ui/StoreView.cpp",
    'r_.text("PS4 USER " + std::to_string(s.profileId), profileX + 62.0f,',
    'r_.text("PS4 USER " + std::to_string(s.profileId), profileX + 62.0f,',
    "retain active user header")
rep("src/ui/StoreView.cpp",
    '            ui::baseline(r_, centerY + 22.0f, kFontSmall), kFontSmall, kMuted);',
    '            ui::baseline(r_, centerY + 22.0f, kFontSmall), kFontSmall, kMuted);\n    r_.textFit("PS4  ·  FW " + s.firmwareVersion, profileX + 62.0f, centerY + 42.0f, 14, kMuted, 210.0f);',
    "firmware under active user")
