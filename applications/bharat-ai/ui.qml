import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 880
    height: 600
    visible: true
    title: "Bharat AI Assistant — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string cfgStatus: ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 12

        Text { text: "Bharat AI Assistant"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            TextField { id: epField; Layout.fillWidth: true; text: aiBackend.endpoint; placeholderText: "Ollama / OpenAI-compatible URL" }
            TextField { id: mdlField; Layout.preferredWidth: 160; text: aiBackend.modelName; placeholderText: "Model" }
            Button { text: "Save"; onClicked: cfgStatus = aiBackend.saveEndpoint(epField.text, mdlField.text) }
        }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            TextArea {
                readOnly: true
                wrapMode: TextArea.Wrap
                text: aiBackend.transcript
                color: BharatPalette.ivory
                background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            TextField {
                id: promptField
                Layout.fillWidth: true
                placeholderText: "Ask Bharat AI anything about your Linux OS, productivity, or coding..."
                onAccepted: { aiBackend.ask(promptField.text); promptField.text = "" }
            }
            Button {
                text: "Send"
                onClicked: { aiBackend.ask(promptField.text); promptField.text = "" }
            }
        }

        Text { text: cfgStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
    }
}
