import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    width: 960
    height: 700
    minimumWidth: 760
    minimumHeight: 540
    visible: true
    title: "Bharat AI Assistant — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string cfgStatus: ""
    property bool showConfig: true

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 12

        // Header retaining existing BHARAT OS branding
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Image {
                source: BharatAppIcon
                Layout.preferredWidth: 38
                Layout.preferredHeight: 38
                fillMode: Image.PreserveAspectFit
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                Text { text: "Bharat AI Assistant"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                Text {
                    text: "OpenAI Responses API + Ollama Local AI  •  Active: " + aiBackend.lastProviderLabel + (aiBackend.lastUsage ? "  •  " + aiBackend.lastUsage : "")
                    color: BharatPalette.mutedSilver; font.pixelSize: 11
                }
            }
            Button {
                text: win.showConfig ? "Hide Settings" : "Settings"
                onClicked: win.showConfig = !win.showConfig
                background: Rectangle { radius: 6; color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy }
                contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: 10; rightPadding: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
            }
        }

        // Configuration Panel (Provider selector + OpenAI card + Ollama card)
        ColumnLayout {
            visible: win.showConfig
            Layout.fillWidth: true
            spacing: 10

            // Provider + Fallback row
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: provRow.implicitHeight + 18
                radius: 8
                color: BharatPalette.deepIndigo
                border.color: BharatPalette.borderNavy
                RowLayout {
                    id: provRow
                    anchors.fill: parent; anchors.margins: 9; spacing: 12
                    Text { text: "AI Provider:"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold }
                    ComboBox {
                        id: providerBox
                        Layout.preferredWidth: 190
                        model: [
                            { code: "openai", label: "OpenAI ChatGPT" },
                            { code: "ollama", label: "Ollama Local AI" }
                        ]
                        textRole: "label"
                        valueRole: "code"
                        Component.onCompleted: currentIndex = (aiBackend.preferredProvider === "ollama") ? 1 : 0
                    }
                    CheckBox {
                        id: fallbackBox
                        text: "Fallback to Ollama if OpenAI fails (disclosed)"
                        checked: aiBackend.fallbackToOllama
                        enabled: providerBox.currentIndex === 0
                        contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter }
                    }
                    Item { Layout.fillWidth: true }
                    Button {
                        text: "Test Connection"
                        enabled: !aiBackend.busy
                        onClicked: aiBackend.testConnection(providerBox.currentIndex === 1 ? "ollama" : "openai")
                    }
                    Button {
                        text: "Save Configuration"
                        enabled: !aiBackend.busy
                        onClicked: {
                            cfgStatus = aiBackend.saveConfiguration(
                                providerBox.currentIndex === 1 ? "ollama" : "openai",
                                fallbackBox.checked,
                                oaiEpField.text,
                                oaiModelField.text,
                                ollEpField.text,
                                ollModelField.text,
                                25
                            );
                        }
                        background: Rectangle { radius: 6; color: BharatPalette.saffron }
                        contentItem: Text { text: parent.text; color: BharatPalette.midnightNavy; font.pixelSize: 11; font.weight: Font.Bold; leftPadding: 12; rightPadding: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    }
                }
            }

            // Side-by-side OpenAI Responses API & Ollama Local AI cards
            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                // OpenAI Responses API panel
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: oaiCol.implicitHeight + 20
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: providerBox.currentIndex === 0 ? BharatPalette.saffron : BharatPalette.borderNavy
                    border.width: providerBox.currentIndex === 0 ? 1.5 : 1

                    ColumnLayout {
                        id: oaiCol
                        anchors.fill: parent; anchors.margins: 10; spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: "OpenAI ChatGPT (Responses API)"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold; Layout.fillWidth: true }
                            Text {
                                text: aiBackend.hasApiKey ? "● Key Stored (" + aiBackend.credentialBackend + ")" : "○ No Key Stored"
                                color: aiBackend.hasApiKey ? BharatPalette.indianGreenBright : "#F59E0B"
                                font.pixelSize: 10
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 6
                            TextField { id: oaiEpField; Layout.fillWidth: true; text: aiBackend.openaiEndpoint; color: BharatPalette.ivory; placeholderText: "https://api.openai.com/v1/responses" }
                            ComboBox {
                                Layout.preferredWidth: 120
                                model: aiBackend.openaiModels
                                Component.onCompleted: {
                                    var idx = aiBackend.openaiModels.indexOf(aiBackend.openaiModel);
                                    if (idx >= 0) currentIndex = idx;
                                }
                                onActivated: oaiModelField.text = currentText
                            }
                            TextField { id: oaiModelField; Layout.preferredWidth: 110; text: aiBackend.openaiModel; color: BharatPalette.ivory; placeholderText: "Model" }
                        }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 6
                            TextField {
                                id: keyField; Layout.fillWidth: true; echoMode: TextInput.Password; color: BharatPalette.ivory
                                placeholderText: aiBackend.hasApiKey ? "Key stored in KDE Wallet (paste new key to replace)" : "Paste newly generated OpenAI key (sk-...)"
                            }
                            Button { text: "Save Key"; onClicked: { cfgStatus = aiBackend.saveApiKey(keyField.text); keyField.text = ""; } }
                            Button { text: "Clear Key"; enabled: aiBackend.hasApiKey; onClicked: cfgStatus = aiBackend.clearApiKey() }
                        }
                    }
                }

                // Ollama Local AI panel
                Rectangle {
                    Layout.preferredWidth: 300
                    implicitHeight: oaiCol.implicitHeight + 20
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: providerBox.currentIndex === 1 ? BharatPalette.indianGreenBright : BharatPalette.borderNavy
                    border.width: providerBox.currentIndex === 1 ? 1.5 : 1

                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 10; spacing: 6
                        Text { text: "Ollama Local AI"; color: BharatPalette.indianGreenBright; font.pixelSize: 12; font.weight: Font.Bold }
                        TextField { id: ollEpField; Layout.fillWidth: true; text: aiBackend.ollamaEndpoint; color: BharatPalette.ivory; placeholderText: "http://127.0.0.1:11434/api/generate" }
                        TextField { id: ollModelField; Layout.fillWidth: true; text: aiBackend.ollamaModel; color: BharatPalette.ivory; placeholderText: "llama3.2" }
                    }
                }
            }

            // Connection & status line
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Text {
                    text: "Status: " + aiBackend.connectionStatus
                    color: aiBackend.connectionStatus.indexOf("connected") >= 0 || aiBackend.connectionStatus.indexOf("Connected") >= 0 ? BharatPalette.indianGreenBright : BharatPalette.mutedSilver
                    font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true
                }
                Text { text: cfgStatus; color: BharatPalette.saffron; font.pixelSize: 11; wrapMode: Text.WordWrap }
            }
        }

        // Conversation Transcript
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 10
            color: BharatPalette.deepIndigo
            border.color: BharatPalette.borderNavy
            ScrollView {
                anchors.fill: parent; anchors.margins: 10; clip: true
                TextArea {
                    readOnly: true; wrapMode: TextArea.Wrap
                    text: aiBackend.transcript
                    color: BharatPalette.ivory; font.pixelSize: 13
                    background: Item {}
                }
            }
        }

        // Prompt bar
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            TextField {
                id: promptField; Layout.fillWidth: true; color: BharatPalette.ivory; enabled: !aiBackend.busy
                placeholderText: aiBackend.busy ? "Waiting for AI response..." : "Ask Bharat AI in English, తెలుగు, or हिन्दी..."
                onAccepted: { aiBackend.ask(promptField.text); promptField.text = ""; }
            }
            Button {
                text: aiBackend.busy ? "Working..." : "Send"
                enabled: !aiBackend.busy
                onClicked: { aiBackend.ask(promptField.text); promptField.text = ""; }
                background: Rectangle { radius: 6; color: BharatPalette.saffron }
                contentItem: Text { text: parent.text; color: BharatPalette.midnightNavy; font.pixelSize: 12; font.weight: Font.Bold; leftPadding: 16; rightPadding: 16; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
            }
            Button { text: "Clear History"; enabled: !aiBackend.busy; onClicked: aiBackend.clearHistory() }
        }
    }
}
