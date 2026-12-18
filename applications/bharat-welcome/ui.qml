import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 880
    height: 580
    visible: true
    title: "Bharat Welcome — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string statusMsg: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Top Tricolor Bar
        Row {
            Layout.fillWidth: true
            Layout.preferredHeight: 5
            Rectangle { width: parent.width / 3; height: 5; color: BharatPalette.saffron }
            Rectangle { width: parent.width / 3; height: 5; color: BharatPalette.ivory }
            Rectangle { width: parent.width - (parent.width / 3) * 2; height: 5; color: BharatPalette.indianGreen }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 28
            spacing: 20

            // Header
            RowLayout {
                Layout.fillWidth: true
                spacing: 16

                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 44
                    Layout.preferredHeight: 44
                    fillMode: Image.PreserveAspectFit
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Text {
                        text: "Welcome to BHARAT OS"
                        color: BharatPalette.ivory
                        font.pixelSize: 28
                        font.weight: Font.Bold
                    }
                    Text {
                        text: "Made in India. Designed for Everyone. · Ganadhipa M.S Softwares Technologies Pvt Ltd"
                        color: BharatPalette.saffron
                        font.pixelSize: 13
                    }
                }

                Rectangle {
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: BharatPalette.borderNavy
                    implicitWidth: sysCol.implicitWidth + 24
                    implicitHeight: sysCol.implicitHeight + 16
                    Column {
                        id: sysCol
                        anchors.centerIn: parent
                        spacing: 2
                        Text { text: welcomeBackend.osName; color: BharatPalette.ivory; font.pixelSize: 12; font.weight: Font.Bold }
                        Text { text: "Kernel " + welcomeBackend.kernelVersion + " · " + welcomeBackend.cpuArch + " · RAM " + welcomeBackend.totalRam; color: BharatPalette.mutedSilver; font.pixelSize: 11 }
                    }
                }
            }

            // Theme Picker
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 124
                radius: 12
                color: BharatPalette.deepIndigo
                border.color: BharatPalette.borderNavy

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 16

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Text { text: "1. Choose Your Desktop Appearance"; color: BharatPalette.ivory; font.pixelSize: 16; font.weight: Font.DemiBold }
                        Text { text: "Switch between Midnight Navy (dark) and Daylight Ivory (light) anytime."; color: BharatPalette.mutedSilver; font.pixelSize: 12 }
                    }

                    Button {
                        text: "Bharat Midnight"
                        onClicked: statusMsg = welcomeBackend.applyTheme("dark")
                    }
                    Button {
                        text: "Bharat Daylight"
                        onClicked: statusMsg = welcomeBackend.applyTheme("light")
                    }
                }
            }

            // Quick Actions Grid
            GridLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                columns: 2
                rowSpacing: 12
                columnSpacing: 12

                Repeater {
                    model: [
                        { title: "Indian Languages & Keyboard", desc: "Configure Telugu, Hindi, Tamil, Kannada & 9 more languages", cmd: "bharat-languages" },
                        { title: "Bharat Settings", desc: "Display, multi-monitor, Wi-Fi, and default search provider", cmd: "bharat-settings" },
                        { title: "Security & Firewall", desc: "Check AppArmor, UFW firewall, and Secure Boot status", cmd: "bharat-security" },
                        { title: "Bharat App Store & Updates", desc: "Install software and verify signed security updates", cmd: "bharat-appstore" }
                    ]
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 10
                        color: BharatPalette.deepIndigo
                        border.color: mouseArea.containsMouse ? BharatPalette.saffron : BharatPalette.borderNavy

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 16
                            spacing: 6
                            Text { text: modelData.title; color: BharatPalette.ivory; font.pixelSize: 15; font.weight: Font.DemiBold }
                            Text { Layout.fillWidth: true; text: modelData.desc; color: BharatPalette.mutedSilver; font.pixelSize: 12; wrapMode: Text.WordWrap }
                        }

                        MouseArea {
                            id: mouseArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: welcomeBackend.launchApp(modelData.cmd)
                        }
                    }
                }
            }

            // Footer
            RowLayout {
                Layout.fillWidth: true
                CheckBox {
                    text: "Show Bharat Welcome on startup"
                    checked: welcomeBackend.autostartEnabled
                    onToggled: welcomeBackend.setAutostart(checked)
                }
                Text {
                    Layout.fillWidth: true
                    text: statusMsg
                    color: BharatPalette.indianGreenBright
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignRight
                }
            }
        }
    }
    }
}
