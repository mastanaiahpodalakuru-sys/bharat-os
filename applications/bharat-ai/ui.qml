import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 880
    height: 620
    visible: true
    title: "Bharat AI Assistant — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string cfgStatus: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 12

            RowLayout {
                spacing: 12
                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 38
                    Layout.preferredHeight: 38
                    fillMode: Image.PreserveAspectFit
                }
                Text { text: "Bharat AI Assistant"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                TextField { id: epField; Layout.fillWidth: true; text: aiBackend.endpoint; color: BharatPalette.ivory; placeholderText: "https://... or http://127.0.0.1:11434/api/generate" }
                TextField { id: mdlField; Layout.preferredWidth: 160; text: aiBackend.modelName; color: BharatPalette.ivory; placeholderText: "Model" }
                Button { text: "Save Endpoint"; onClicked: cfgStatus = aiBackend.saveEndpoint(epField.text, mdlField.text) }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                TextField {
                    id: keyField
                    Layout.fillWidth: true
                    echoMode: TextInput.Password
                    color: BharatPalette.ivory
                    placeholderText: aiBackend.hasApiKey ? "API key stored securely in KWallet / Secret Service (enter new to replace)" : "Optional remote API key (stored in KWallet / Secret Service, never plaintext)"
                }
                Button {
                    text: "Save Key"
                    onClicked: { cfgStatus = aiBackend.saveApiKey(keyField.text); keyField.text = "" }
                }
                Button {
                    text: "Clear Key"
                    enabled: aiBackend.hasApiKey
                    onClicked: cfgStatus = aiBackend.clearApiKey()
                }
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
                        text: aiBackend.transcript
                        color: BharatPalette.ivory
                        background: Item {}
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                TextField {
                    id: promptField
                    Layout.fillWidth: true
                    color: BharatPalette.ivory
                    enabled: !aiBackend.busy
                    placeholderText: aiBackend.busy ? "Bharat AI is responding..." : "Ask Bharat AI anything about your Linux OS, productivity, or coding..."
                    onAccepted: { aiBackend.ask(promptField.text); promptField.text = "" }
                }
                Button {
                    text: aiBackend.busy ? "Working..." : "Send"
                    enabled: !aiBackend.busy
                    onClicked: { aiBackend.ask(promptField.text); promptField.text = "" }
                }
            }

            Text { text: cfgStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12; wrapMode: Text.WordWrap }
        }
    }
}
