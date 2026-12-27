import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    width: 960
    height: 700
    minimumWidth: 740
    minimumHeight: 540
    title: "Bharat Voice AI — BHARAT OS"
    color: BharatPalette.midnightNavy

    property bool showSettings: false
    property bool pulseState: false

    Connections {
        target: voiceBackend
        function onWakeActivated() {
            win.show();
            win.raise();
            win.requestActivate();
        }
    }

    Timer {
        interval: 450
        repeat: true
        running: voiceBackend.listening
        onTriggered: win.pulseState = !win.pulseState
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 12

        // 1. Header with state pill, privacy indicator & settings toggle
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            // Animated vector mic emblem
            Rectangle {
                width: 44
                height: 44
                radius: 22
                color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.deepIndigo
                border.color: BharatPalette.saffron
                border.width: 2
                Column {
                    anchors.centerIn: parent
                    spacing: 2
                    Rectangle { width: 10; height: 15; radius: 5; color: BharatPalette.ivory; anchors.horizontalCenter: parent.horizontalCenter }
                    Rectangle { width: 16; height: 2; radius: 1; color: BharatPalette.ivory; anchors.horizontalCenter: parent.horizontalCenter }
                    Rectangle { width: 2; height: 5; color: BharatPalette.ivory; anchors.horizontalCenter: parent.horizontalCenter }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: voiceBackend.personalizedGreeting
                    color: BharatPalette.ivory
                    font.pixelSize: 19
                    font.weight: Font.Bold
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
                RowLayout {
                    spacing: 8
                    Rectangle {
                        height: 18
                        radius: 9
                        color: "#1B3F6B"
                        implicitWidth: stateTxt.implicitWidth + 14
                        Text {
                            id: stateTxt
                            anchors.centerIn: parent
                            text: voiceBackend.assistantState
                            color: BharatPalette.saffron
                            font.pixelSize: 9
                            font.weight: Font.Bold
                        }
                    }
                    Rectangle {
                        height: 18
                        radius: 9
                        color: voiceBackend.micPermission ? (voiceBackend.listening ? "#6E2E14" : "#1A4D2E") : "#5A2424"
                        implicitWidth: privTxt.implicitWidth + 14
                        Text {
                            id: privTxt
                            anchors.centerIn: parent
                            text: voiceBackend.privacyStatus
                            color: BharatPalette.ivory
                            font.pixelSize: 9
                        }
                    }
                }
            }

            Button {
                text: voiceBackend.wakeEnabled ? "Hey Bharat: ON" : "Hey Bharat: OFF"
                onClicked: voiceBackend.setWakeEnabled(!voiceBackend.wakeEnabled)
                background: Rectangle {
                    radius: 6
                    color: voiceBackend.wakeEnabled ? "#1B3F6B" : BharatPalette.deepIndigo
                    border.color: voiceBackend.wakeEnabled ? BharatPalette.saffron : BharatPalette.borderNavy
                }
                contentItem: Text {
                    text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11
                    leftPadding: 10; rightPadding: 10
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
            }

            Button {
                text: win.showSettings ? "Back" : "Settings"
                onClicked: win.showSettings = !win.showSettings
                background: Rectangle {
                    radius: 6
                    color: win.showSettings ? BharatPalette.saffron : BharatPalette.deepIndigo
                    border.color: BharatPalette.borderNavy
                }
                contentItem: Text {
                    text: parent.text
                    color: win.showSettings ? BharatPalette.midnightNavy : BharatPalette.ivory
                    font.pixelSize: 11; font.weight: Font.DemiBold
                    leftPadding: 10; rightPadding: 10
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
            }
        }

        // 2A. Main Voice AI View
        ColumnLayout {
            visible: !win.showSettings
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            // Animated mic + live waveform card
            Rectangle {
                Layout.fillWidth: true
                height: 122
                radius: 12
                color: BharatPalette.deepIndigo
                border.color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.borderNavy
                border.width: voiceBackend.listening ? 2 : 1

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 20
                    anchors.rightMargin: 20
                    spacing: 20

                    Rectangle {
                        width: 76; height: 76; radius: 38
                        color: voiceBackend.listening
                            ? (win.pulseState ? "#FF6B1A" : BharatPalette.saffron)
                            : (micMa.containsMouse ? "#FF9933" : "#1F355A")
                        border.color: voiceBackend.listening ? "#FFFFFF" : BharatPalette.saffron
                        border.width: 2

                        Item {
                            anchors.centerIn: parent; width: 30; height: 36
                            Rectangle { visible: voiceBackend.listening; width: 18; height: 18; radius: 3; color: "#FFFFFF"; anchors.centerIn: parent }
                            Item {
                                visible: !voiceBackend.listening; anchors.fill: parent
                                Rectangle { width: 14; height: 22; radius: 7; color: "#FFFFFF"; anchors.horizontalCenter: parent.horizontalCenter; y: 2 }
                                Rectangle { width: 24; height: 14; radius: 12; color: "transparent"; border.color: "#FFFFFF"; border.width: 2.5; anchors.horizontalCenter: parent.horizontalCenter; y: 14 }
                                Rectangle { width: 2.5; height: 7; color: "#FFFFFF"; anchors.horizontalCenter: parent.horizontalCenter; y: 27 }
                                Rectangle { width: 14; height: 2.5; radius: 1; color: "#FFFFFF"; anchors.horizontalCenter: parent.horizontalCenter; y: 33 }
                            }
                        }
                        MouseArea {
                            id: micMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: voiceBackend.listening ? voiceBackend.stopListening() : voiceBackend.listenOnce()
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Text {
                            text: voiceBackend.status
                            color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.ivory
                            font.pixelSize: 13; font.weight: Font.DemiBold
                            wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        // Live listening waveform (driven by real RMS mic level)
                        Row {
                            spacing: 4
                            height: 28
                            Repeater {
                                model: 18
                                delegate: Rectangle {
                                    width: 5
                                    radius: 2.5
                                    anchors.verticalCenter: parent.verticalCenter
                                    height: {
                                        var base = 5;
                                        var amp = voiceBackend.listening ? Math.max(12, voiceBackend.micLevel * 0.28) : (voiceBackend.micLevel * 0.22);
                                        var wave = Math.abs(Math.sin((index * 0.7) + (win.pulseState ? 1.2 : 0.0)));
                                        return Math.min(26, base + amp * wave);
                                    }
                                    color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.indianGreenBright
                                }
                            }
                        }
                        Text {
                            text: "Voice Engine: " + voiceBackend.lastEngine + "  •  ChatGPT: " + (voiceBackend.hasOpenAIKey ? "Key Stored" : "Offline/Unconfigured") + "  •  Selected Action: " + voiceBackend.selectedAction
                            color: BharatPalette.mutedSilver; font.pixelSize: 10
                            elide: Text.ElideRight; Layout.fillWidth: true
                        }
                    }
                }
            }

            // Recognized speech + response summary cards
            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 54
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: BharatPalette.borderNavy
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 8; spacing: 2
                        Text { text: "Recognized Speech"; color: BharatPalette.mutedSilver; font.pixelSize: 9; font.weight: Font.Bold }
                        Text { text: voiceBackend.recognizedSpeech || "(waiting for command)"; color: BharatPalette.ivory; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 54
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: BharatPalette.borderNavy
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 8; spacing: 2
                        Text { text: "Last Assistant Reply"; color: BharatPalette.mutedSilver; font.pixelSize: 9; font.weight: Font.Bold }
                        Text { text: voiceBackend.assistantReply; color: BharatPalette.indianGreenBright; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }
            }

            // Clarification Choices Panel (shown whenever multiple matches exist!)
            Rectangle {
                visible: voiceBackend.clarificationChoices.length > 0
                Layout.fillWidth: true
                implicitHeight: choiceCol.implicitHeight + 16
                radius: 10
                color: "#1B2E52"
                border.color: BharatPalette.saffron
                border.width: 1.5

                ColumnLayout {
                    id: choiceCol
                    anchors.fill: parent; anchors.margins: 10; spacing: 8
                    Text { text: "Please choose which one to open:"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold }
                    Flow {
                        Layout.fillWidth: true; spacing: 8
                        Repeater {
                            model: voiceBackend.clarificationChoices
                            delegate: Button {
                                text: modelData.id + ". " + modelData.label
                                onClicked: voiceBackend.selectChoice(modelData.label)
                                background: Rectangle { radius: 6; color: parent.hovered ? BharatPalette.saffron : BharatPalette.deepIndigo; border.color: BharatPalette.saffron }
                                contentItem: Text {
                                    text: parent.text
                                    color: parent.hovered ? BharatPalette.midnightNavy : BharatPalette.ivory
                                    font.pixelSize: 12; font.weight: Font.DemiBold
                                    leftPadding: 12; rightPadding: 12
                                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }
                }
            }

            // Sensitive Action Confirmation Bar (Restart / Shutdown)
            Rectangle {
                visible: voiceBackend.needsConfirmation
                Layout.fillWidth: true
                height: 54
                radius: 10
                color: "#4B1D1D"
                border.color: BharatPalette.dangerCrimson
                border.width: 1.5
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 10
                    Text { text: "Confirm action: " + voiceBackend.pendingActionLabel; color: "#FFFFFF"; font.pixelSize: 13; font.weight: Font.Bold; Layout.fillWidth: true }
                    Button { text: "Confirm"; onClicked: voiceBackend.confirmPendingAction(true) }
                    Button { text: "Cancel"; onClicked: voiceBackend.confirmPendingAction(false) }
                }
            }

            // Conversation transcript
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
                        text: voiceBackend.transcript
                        color: BharatPalette.ivory; font.pixelSize: 13
                        background: Item {}
                    }
                }
            }

            // Quick commands
            Flow {
                Layout.fillWidth: true; spacing: 6
                Repeater {
                    model: ["Open settings", "Open browser", "Today's weather", "Battery status", "Storage status", "Wi-Fi status", "Mute"]
                    delegate: Button {
                        text: modelData; implicitHeight: 28; enabled: !voiceBackend.busy
                        onClicked: voiceBackend.runCommand(modelData)
                        background: Rectangle { radius: 14; color: parent.hovered ? "#2A4575" : BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy }
                        contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 10; leftPadding: 10; rightPadding: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    }
                }
            }

            // Input bar
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                TextField {
                    id: cmdField; Layout.fillWidth: true; color: BharatPalette.ivory; enabled: !voiceBackend.busy
                    placeholderText: "Type a command or ask ChatGPT (English / తెలుగు / हिन्दी)..."
                    onAccepted: { voiceBackend.runCommand(cmdField.text); cmdField.text = ""; }
                }
                Button {
                    text: voiceBackend.busy ? "..." : "Send"
                    enabled: !voiceBackend.busy
                    onClicked: { voiceBackend.runCommand(cmdField.text); cmdField.text = ""; }
                    background: Rectangle { radius: 6; color: BharatPalette.saffron }
                    contentItem: Text { text: parent.text; color: BharatPalette.midnightNavy; font.pixelSize: 12; font.weight: Font.Bold; leftPadding: 16; rightPadding: 16; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
                Button { text: "Clear"; onClicked: voiceBackend.clearHistory() }
            }
        }

        // 2B. Settings View (Profile, Voice, Language, Privacy, OpenAI Key)
        ScrollView {
            visible: win.showSettings
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            ColumnLayout {
                width: Math.max(win.width - 60, 500)
                spacing: 14

                // Identity Profile
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: profCol.implicitHeight + 24; radius: 10
                    color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                    ColumnLayout {
                        id: profCol; anchors.fill: parent; anchors.margins: 12; spacing: 8
                        Text { text: "Account Identity (UID " + voiceBackend.userId + " / " + voiceBackend.username + ")"; color: BharatPalette.saffron; font.pixelSize: 13; font.weight: Font.Bold }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            TextField { id: fullNameField; Layout.fillWidth: true; text: voiceBackend.fullName; color: BharatPalette.ivory; placeholderText: "Full name" }
                            TextField { id: prefNameField; Layout.preferredWidth: 180; text: voiceBackend.preferredName; color: BharatPalette.ivory; placeholderText: "Preferred first name" }
                            Button { text: "Save Profile"; onClicked: voiceBackend.saveProfile(fullNameField.text, prefNameField.text) }
                        }
                    }
                }

                // Voice, Language & Privacy
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: voiceCol.implicitHeight + 24; radius: 10
                    color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                    ColumnLayout {
                        id: voiceCol; anchors.fill: parent; anchors.margins: 12; spacing: 8
                        Text { text: "Voice, Language & Microphone Privacy"; color: BharatPalette.saffron; font.pixelSize: 13; font.weight: Font.Bold }
                        RowLayout {
                            spacing: 12
                            Text { text: "Language:"; color: BharatPalette.ivory; font.pixelSize: 12 }
                            ComboBox {
                                Layout.preferredWidth: 190
                                model: voiceBackend.languages; textRole: "label"; valueRole: "code"
                                Component.onCompleted: {
                                    for (var i = 0; i < voiceBackend.languages.length; i++) {
                                        if (voiceBackend.languages[i].code === voiceBackend.voiceLang) { currentIndex = i; break; }
                                    }
                                }
                                onActivated: if (currentIndex >= 0) voiceBackend.setVoiceLang(voiceBackend.languages[currentIndex].code)
                            }
                            Button { text: "Test Voice"; onClicked: voiceBackend.testVoice() }
                            Button { text: "Check Mic"; onClicked: voiceBackend.refreshMic() }
                        }
                        RowLayout {
                            spacing: 18
                            CheckBox { text: "Allow Microphone"; checked: voiceBackend.micPermission; onToggled: voiceBackend.setMicPermission(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                            CheckBox { text: "Speak Replies (TTS)"; checked: voiceBackend.ttsEnabled; onToggled: voiceBackend.setTtsEnabled(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                            CheckBox { text: "Natural Online Voice (gTTS)"; checked: voiceBackend.naturalTts; onToggled: voiceBackend.setNaturalTts(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                        }
                        CheckBox {
                            text: "Single-utterance Cloud STT for Telugu/Hindi (uses OpenAI Whisper ONLY when you speak — never continuous)"
                            checked: voiceBackend.cloudSttEnabled; onToggled: voiceBackend.setCloudSttEnabled(checked)
                            contentItem: Text { text: parent.text; color: BharatPalette.mutedSilver; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }

                // OpenAI ChatGPT Settings (key stored ONLY in KWallet / Secret Service)
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: aiCol.implicitHeight + 24; radius: 10
                    color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                    ColumnLayout {
                        id: aiCol; anchors.fill: parent; anchors.margins: 12; spacing: 8
                        Text { text: "OpenAI ChatGPT API (Stored Securely in KWallet / Secret Service)"; color: BharatPalette.saffron; font.pixelSize: 13; font.weight: Font.Bold }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            TextField { id: epField; Layout.fillWidth: true; text: voiceBackend.openaiEndpoint; color: BharatPalette.ivory }
                            TextField { id: mdlField; Layout.preferredWidth: 150; text: voiceBackend.openaiModel; color: BharatPalette.ivory }
                            Button { text: "Save Endpoint"; onClicked: voiceBackend.saveOpenAISettings(epField.text, mdlField.text) }
                        }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            TextField {
                                id: apiKeyField; Layout.fillWidth: true; echoMode: TextInput.Password; color: BharatPalette.ivory
                                placeholderText: voiceBackend.hasOpenAIKey ? "API key stored securely (enter new to replace)" : "Enter OpenAI API key (sk-..., never logged or saved plaintext)"
                            }
                            Button { text: "Save Key"; onClicked: { voiceBackend.saveOpenAIKey(apiKeyField.text); apiKeyField.text = ""; } }
                            Button { text: "Clear Key"; enabled: voiceBackend.hasOpenAIKey; onClicked: voiceBackend.clearOpenAIKey() }
                        }
                    }
                }

                Text { text: voiceBackend.settingsStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12; wrapMode: Text.WordWrap }
            }
        }
    }
}
