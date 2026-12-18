import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 960
    height: 620
    visible: true
    title: "Bharat Settings — BHARAT OS"
    color: BharatPalette.midnightNavy

    property int activeTab: 0
    property string feedback: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        RowLayout {
            anchors.fill: parent
            spacing: 0

            // Sidebar
            Rectangle {
                Layout.preferredWidth: 240
                Layout.fillHeight: true
                color: BharatPalette.deepIndigo
                border.color: BharatPalette.borderNavy

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 10

                    RowLayout {
                        spacing: 10
                        Image {
                            source: BharatAppIcon
                            Layout.preferredWidth: 32
                            Layout.preferredHeight: 32
                            fillMode: Image.PreserveAspectFit
                        }
                        Text {
                            text: "BHARAT SETTINGS"
                            color: BharatPalette.saffron
                            font.pixelSize: 13
                            font.weight: Font.Bold
                            font.letterSpacing: 1.5
                        }
                    }

                    Repeater {
                        model: ["Appearance & Theme", "Display & Monitors", "Network", "Search Provider", "About & Time"]
                        delegate: Button {
                            Layout.fillWidth: true
                            text: modelData
                            highlighted: activeTab === index
                            onClicked: activeTab = index
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Button {
                        Layout.fillWidth: true
                        text: "Refresh System State"
                        onClicked: settingsBackend.refreshAll()
                    }
                }
            }

            // Content Stack
            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 24
                currentIndex: activeTab

                // Tab 0: Appearance
                ColumnLayout {
                    spacing: 16
                    Text { text: "Appearance & Theme"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                    Text { text: "Apply official BHARAT OS color palettes across KDE Plasma and Qt apps."; color: BharatPalette.mutedSilver; font.pixelSize: 13 }
                    RowLayout {
                        spacing: 12
                        Button { text: "Bharat Midnight (Dark)"; onClicked: feedback = settingsBackend.setColorScheme("BharatMidnight") }
                        Button { text: "Bharat Daylight (Light)"; onClicked: feedback = settingsBackend.setColorScheme("BharatDaylight") }
                        Button { text: "Full Plasma Theme Settings"; onClicked: settingsBackend.openKcm("kcm_lookandfeel") }
                    }
                    Text { text: feedback; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
                    Item { Layout.fillHeight: true }
                }

                // Tab 1: Display
                ColumnLayout {
                    spacing: 14
                    Text { text: "Display & Multi-Monitor"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                    Button { text: "Open Multi-Monitor Arrangement (KScreen)"; onClicked: settingsBackend.openKcm("kcm_kscreen") }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 8
                        color: BharatPalette.deepIndigo
                        border.color: BharatPalette.borderNavy
                        ScrollView {
                            anchors.fill: parent
                            anchors.margins: 8
                            TextArea {
                                readOnly: true
                                text: settingsBackend.displaySummary
                                color: BharatPalette.ivory
                                background: Item {}
                            }
                        }
                    }
                }

                // Tab 2: Network
                ColumnLayout {
                    spacing: 14
                    Text { text: "NetworkManager Interfaces"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                    Button { text: "Configure Wi-Fi & Connections"; onClicked: settingsBackend.openKcm("kcm_networkmanagement") }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 8
                        color: BharatPalette.deepIndigo
                        border.color: BharatPalette.borderNavy
                        ScrollView {
                            anchors.fill: parent
                            anchors.margins: 8
                            TextArea {
                                readOnly: true
                                text: settingsBackend.networkSummary
                                color: BharatPalette.ivory
                                background: Item {}
                            }
                        }
                    }
                }

                // Tab 3: Search Provider
                ColumnLayout {
                    spacing: 14
                    Text { text: "Default Search Provider"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                    Text {
                        text: "Current active provider: " + settingsBackend.searchProvider + "\n(Bharat Search becomes default once operational.)"
                        color: BharatPalette.mutedSilver
                        font.pixelSize: 13
                    }
                    RowLayout {
                        spacing: 10
                        Button { text: "Bharat Search"; onClicked: feedback = settingsBackend.setSearchProvider("bharat-search") }
                        Button { text: "DuckDuckGo"; onClicked: feedback = settingsBackend.setSearchProvider("duckduckgo") }
                        Button { text: "Brave Search"; onClicked: feedback = settingsBackend.setSearchProvider("brave") }
                        Button { text: "Google"; onClicked: feedback = settingsBackend.setSearchProvider("google") }
                    }
                    Text { text: feedback; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
                    Item { Layout.fillHeight: true }
                }

                // Tab 4: About & Time
                ColumnLayout {
                    spacing: 14
                    Text { text: "System & Timezone"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                    Button { text: "Adjust Date & Time"; onClicked: settingsBackend.openKcm("kcm_clock") }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 8
                        color: BharatPalette.deepIndigo
                        border.color: BharatPalette.borderNavy
                        ScrollView {
                            anchors.fill: parent
                            anchors.margins: 8
                            TextArea {
                                readOnly: true
                                text: settingsBackend.systemSummary
                                color: BharatPalette.ivory
                                background: Item {}
                            }
                        }
                    }
                }
            }
        }
    }
}
