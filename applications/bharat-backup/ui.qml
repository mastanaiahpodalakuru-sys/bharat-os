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

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14

        Text { text: "Bharat Backup"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
        Text { text: "Create verified snapshot backups and schedule daily systemd timers."; color: BharatPalette.mutedSilver; font.pixelSize: 12 }

        GridLayout {
            Layout.fillWidth: true
            columns: 2
            rowSpacing: 10
            columnSpacing: 12

            Text { text: "Source Folder / File:"; color: BharatPalette.ivory; font.pixelSize: 13 }
            TextField { id: srcField; Layout.fillWidth: true; text: backupBackend.sourcePath }

            Text { text: "Backup Destination:"; color: BharatPalette.ivory; font.pixelSize: 13 }
            TextField { id: dstField; Layout.fillWidth: true; text: backupBackend.destinationPath }
        }

        RowLayout {
            spacing: 12
            Button {
                text: "Run Verified Snapshot Now"
                onClicked: backupStatus = backupBackend.runBackup(srcField.text, dstField.text)
            }
            Button {
                text: "Enable Daily Timer"
                onClicked: backupStatus = backupBackend.enableDailySchedule(srcField.text, dstField.text)
            }
        }

        Text { text: backupStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12; wrapMode: Text.WordWrap }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            TextArea {
                readOnly: true
                font.family: "Noto Sans Mono"
                font.pixelSize: 11
                text: backupBackend.logText
                color: BharatPalette.ivory
                background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
            }
        }
    }
}
