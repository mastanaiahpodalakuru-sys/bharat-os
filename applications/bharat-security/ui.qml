import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 940
    height: 620
    visible: true
    title: "Bharat Security Center — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string actionFeedback: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 24
            spacing: 16

            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 40
                    Layout.preferredHeight: 40
                    fillMode: Image.PreserveAspectFit
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: "Bharat Security Center"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
                    Text { text: "AppArmor, Firewall, Disk Encryption, Secure Boot, Audit Logs & SBOM"; color: BharatPalette.mutedSilver; font.pixelSize: 12 }
                }
                Button { text: "Refresh"; enabled: !securityBackend.busy; onClicked: securityBackend.refresh() }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                rowSpacing: 12
                columnSpacing: 12

                Repeater {
                    model: [
                        { title: "AppArmor MAC", status: securityBackend.apparmorStatus },
                        { title: "UFW Firewall", status: securityBackend.firewallStatus },
                        { title: "Secure Boot", status: securityBackend.secureBootStatus },
                        { title: "Disk Encryption (LUKS)", status: securityBackend.encryptionStatus }
                    ]
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 84
                        radius: 10
                        color: BharatPalette.deepIndigo
                        border.color: BharatPalette.borderNavy
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 4
                            Text { text: modelData.title; color: BharatPalette.saffron; font.pixelSize: 13; font.weight: Font.Bold }
                            Text { Layout.fillWidth: true; text: modelData.status; color: BharatPalette.ivory; font.pixelSize: 13; wrapMode: Text.WordWrap }
                        }
                    }
                }
            }

            RowLayout {
                spacing: 12
                Button { text: "Enable UFW Firewall (Admin)"; enabled: !securityBackend.busy; onClicked: securityBackend.enableFirewall() }
                Button { text: "Export SBOM (SPDX JSON)"; enabled: !securityBackend.busy; onClicked: securityBackend.exportSbom() }
                Text { Layout.fillWidth: true; text: securityBackend.statusText; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
            }

            Text { text: "Recent System & Security Warning Logs (journald)"; color: BharatPalette.ivory; font.pixelSize: 14; font.weight: Font.DemiBold }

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
                        font.family: "Noto Sans Mono"
                        font.pixelSize: 11
                        text: securityBackend.logsText
                        color: BharatPalette.ivory
                        background: Item {}
                    }
                }
            }
        }
    }
}
