import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 860
    height: 560
    visible: true
    title: "Bharat Update Manager — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string opStatus: ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 16

        Text { text: "Bharat Update Manager"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 68
            radius: 10
            color: BharatPalette.deepIndigo
            border.color: updateBackend.rebootRequired ? BharatPalette.warningAmber : BharatPalette.borderNavy

            RowLayout {
                anchors.fill: parent
                anchors.margins: 16
                Text {
                    Layout.fillWidth: true
                    text: updateBackend.summary + (updateBackend.rebootRequired ? " · Reboot recommended." : "")
                    color: BharatPalette.ivory
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }
                Button { text: "Check Now"; onClicked: opStatus = updateBackend.refreshMetadata() }
                Button { text: "Install Signed Updates"; onClicked: opStatus = updateBackend.applyUpdates() }
            }
        }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            TextArea {
                readOnly: true
                font.family: "Noto Sans Mono"
                font.pixelSize: 12
                text: updateBackend.updatesText
                color: BharatPalette.ivory
                background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
            }
        }

        Text { text: opStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
    }
}
