import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 920
    height: 600
    visible: true
    title: "Bharat Search — BHARAT OS"
    color: BharatPalette.midnightNavy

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
                Text { text: "BHARAT SEARCH"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                TextField {
                    id: queryField
                    Layout.fillWidth: true
                    color: BharatPalette.ivory
                    placeholderText: "Search Indian government services, education, news, web..."
                    onAccepted: searchBackend.search(queryField.text, catCombo.currentText, langCombo.currentText)
                }
                ComboBox { id: catCombo; model: searchBackend.categories }
                ComboBox { id: langCombo; model: ["en-IN", "te-IN", "hi-IN", "ta-IN", "kn-IN", "ml-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "or-IN", "as-IN", "ur-IN"] }
                Button {
                    text: searchBackend.busy ? "Searching..." : "Search"
                    enabled: !searchBackend.busy
                    onClicked: searchBackend.search(queryField.text, catCombo.currentText, langCombo.currentText)
                }
            }

            Text {
                Layout.fillWidth: true
                text: searchBackend.disclosure
                color: BharatPalette.saffron
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }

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
                        wrapMode: TextArea.Wrap
                        text: searchBackend.resultsText
                        color: BharatPalette.ivory
                        background: Item {}
                    }
                }
            }
        }
    }
}
