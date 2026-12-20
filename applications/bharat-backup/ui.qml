import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 860
    height: 540
    visible: true
    title: "Bharat Backup — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string backupStatus: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 24
            spacing: 14

            RowLayout {
                spacing: 12
                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 38
                    Layout.preferredHeight: 38
                    fillMode: Image.PreserveAspectFit
                }
                ColumnLayout {
                    Text { text: "Bharat Backup"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
                    Text { text: "Create verified snapshot backups and schedule daily systemd timers."; color: BharatPalette.mutedSilver; font.pixelSize: 12 }
                }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                rowSpacing: 10
                columnSpacing: 12

                Text { text: "Source Folder / File:"; color: BharatPalette.ivory; font.pixelSize: 13 }
                TextField { id: srcField; Layout.fillWidth: true; text: backupBackend.sourcePath; color: BharatPalette.ivory }

                Text { text: "Backup Destination:"; color: BharatPalette.ivory; font.pixelSize: 13 }
                TextField { id: dstField; Layout.fillWidth: true; text: backupBackend.destinationPath; color: BharatPalette.ivory }
            }

            RowLayout {
                spacing: 12
                Button {
                    text: backupBackend.busy ? "Running..." : "Run Verified Snapshot Now"
                    enabled: !backupBackend.busy
                    onClicked: backupBackend.runBackup(srcField.text, dstField.text)
                }
                Button {
                    text: "Enable Daily Timer"
                    enabled: !backupBackend.busy
                    onClicked: backupBackend.enableDailySchedule(srcField.text, dstField.text)
                }
            }

            Text { text: backupBackend.statusText; color: BharatPalette.indianGreenBright; font.pixelSize: 12; wrapMode: Text.WordWrap }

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
                        text: backupBackend.logText
                        color: BharatPalette.ivory
                        background: Item {}
                    }
                }
            }
        }
    }
}
