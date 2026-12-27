// BHARAT OS — Windows-Familiar KDE Plasma Panel & Desktop Layout Script
// Applied by Look-and-Feel package org.bharatos.desktop

var panel = new Panel;
panel.location = "bottom";
panel.height = 44;
panel.alignment = "center";
panel.hiding = "none";

// Start Button (Kickoff Launcher) with custom Bharat OS icon
var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "bharat-start");
kickoff.writeConfig("favoritesPortedToKAstats", "true");
kickoff.writeConfig("favorites", [
    "bharat-pc.desktop",
    "bharat-voice.desktop",
    "bharat-search.desktop",
    "bharat-welcome.desktop",
    "bharat-languages.desktop",
    "bharat-appstore.desktop",
    "bharat-settings.desktop",
    "bharat-security.desktop",
    "org.kde.dolphin.desktop",
    "org.kde.konsole.desktop"
].join(","));
kickoff.currentConfigGroup = ["Shortcuts"];
kickoff.writeConfig("global", "Alt+F1");

// Task Manager (Windows-familiar pinned apps + window previews)
var taskManager = panel.addWidget("org.kde.plasma.icontasks");
taskManager.currentConfigGroup = ["General"];
taskManager.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:bharat-search.desktop",
    "applications:bharat-voice.desktop",
    "applications:bharat-appstore.desktop",
    "applications:bharat-settings.desktop",
    "applications:bharat-security.desktop",
    "applications:bharat-ai.desktop",
    "applications:org.kde.konsole.desktop"
].join(","));
taskManager.writeConfig("groupedTaskVisualization", "2");

panel.addWidget("org.kde.plasma.marginsseparator");

// System Tray (Network, Audio, Input/Language, Notifications)
var systray = panel.addWidget("org.kde.plasma.systemtray");
systray.currentConfigGroup = ["General"];

// Clock & Calendar
var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("use24hFormat", "0");

// Show Desktop Peek at far right (Windows-familiar corner button)
panel.addWidget("org.kde.plasma.showdesktop");

// Configure Windows-style desktop icons & wallpaper across all screens
for (var i = 0; i < desktops().length; i++) {
    var d = desktops()[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/BharatMidnight/contents/images/1920x1080.png");
    // Windows-style vertical top-to-bottom desktop icon grid on the left edge
    d.currentConfigGroup = ["General"];
    d.writeConfig("arrangement", "1");
    d.writeConfig("alignment", "0");
    d.writeConfig("iconSize", "3");
    d.writeConfig("sortMode", "0");
    d.writeConfig("labelWidth", "2");
    d.writeConfig("positions", "1,3,desktop:/bharat-pc.desktop,0,0,desktop:/trash.desktop,1,0,desktop:/bharat-welcome.desktop,2,0,desktop:/org.kde.dolphin.desktop,3,0");
}
