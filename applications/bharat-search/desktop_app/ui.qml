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

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14

        Text { text: "BHARAT SEARCH"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            TextField {
                id: queryField
                Layout.fillWidth: true
                placeholderText: "Search Indian government services, education, news, web..."
                onAccepted: searchBackend.search(queryField.text, catCombo.currentText, langCombo.currentText)
            }
            ComboBox { id: catCombo; model: searchBackend.categories }
            ComboBox { id: langCombo; model: ["en-IN", "te-IN", "hi-IN", "ta-IN", "kn-IN", "ml-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "or-IN", "as-IN", "ur-IN"] }
            Button {
                text: "Search"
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

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            TextArea {
                readOnly: true
                wrapMode: TextArea.Wrap
                text: searchBackend.resultsText
                color: BharatPalette.ivory
                background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
            }
        }
    }
}
