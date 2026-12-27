import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    // Compact Apple Siri-style floating pill at bottom-center; expands cleanly for Settings/Keyboard
    width: showSettings ? 760 : 460
    height: showSettings ? 580 : (showKeyboard || voiceBackend.clarificationChoices.length > 0 || voiceBackend.needsConfirmation ? 290 : 215)
    x: Math.max(0, (Screen.width - width) / 2)
    y: Math.max(0, Screen.height - height - 72)
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: "transparent"
    title: "Bharat Voice AI"

    property bool showSettings: false
    property bool showKeyboard: false
    property real orbPhase: 0.0

    Connections {
        target: voiceBackend
        function onWakeActivated() {
            win.show();
            win.raise();
            win.requestActivate();
        }
    }

    Timer {
        interval: 60
        repeat: true
        running: voiceBackend.listening || voiceBackend.busy
        onTriggered: win.orbPhase += 0.22
    }

    Rectangle {
        anchors.fill: parent
        radius: 24
        color: "#EC0B132B"
        border.color: voiceBackend.listening ? BharatPalette.saffron : (voiceBackend.needsConfirmation ? BharatPalette.dangerCrimson : "#44FF9933")
        border.width: voiceBackend.listening ? 2 : 1.2

        // Allow dragging the floating Siri pill anywhere on screen
        MouseArea {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: 36
            property point dragStart
            onPressed: (mouse) => { dragStart = Qt.point(mouse.x, mouse.y) }
            onPositionChanged: (mouse) => {
                if (pressed) {
                    win.x += mouse.x - dragStart.x
                    win.y += mouse.y - dragStart.y
                }
            }
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10

            // Top mini-bar: state pill + privacy dot + Keyboard / Settings / Close
            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    width: 8; height: 8; radius: 4
                    color: !voiceBackend.micPermission ? "#DC2626" : (voiceBackend.listening ? "#FF9933" : "#1EA83C")
                }

                Text {
                    text: voiceBackend.listening
                        ? "LISTENING"
                        : (voiceBackend.busy ? "THINKING" : voiceBackend.assistantState)
                    color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.mutedSilver
                    font.pixelSize: 10
                    font.weight: Font.Bold
                }

                Item { Layout.fillWidth: true }

                Button {
                    visible: !win.showSettings
                    text: "Type"
                    implicitHeight: 24
                    onClicked: win.showKeyboard = !win.showKeyboard
                    background: Rectangle { radius: 12; color: win.showKeyboard ? "#27345A" : "transparent"; border.color: "#33FFFFFF" }
                    contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 10; leftPadding: 9; rightPadding: 9; verticalAlignment: Text.AlignVCenter }
                }

                Button {
                    text: win.showSettings ? "Done" : "Settings"
                    implicitHeight: 24
                    onClicked: win.showSettings = !win.showSettings
                    background: Rectangle { radius: 12; color: win.showSettings ? BharatPalette.saffron : "transparent"; border.color: "#33FFFFFF" }
                    contentItem: Text {
                        text: parent.text
                        color: win.showSettings ? BharatPalette.midnightNavy : BharatPalette.ivory
                        font.pixelSize: 10; font.weight: win.showSettings ? Font.Bold : Font.Normal
                        leftPadding: 9; rightPadding: 9; verticalAlignment: Text.AlignVCenter
                    }
                }

                Button {
                    text: "×"
                    implicitWidth: 26; implicitHeight: 24
                    onClicked: Qt.quit()
                    background: Rectangle { radius: 12; color: parent.hovered ? "#88DC2626" : "transparent" }
                    contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 14; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
            }

            // ============================================================
            // COMPACT APPLE SIRI-STYLE ORB VIEW
            // ============================================================
            ColumnLayout {
                visible: !win.showSettings
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                // Live spoken response + recognized text
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Text {
                        text: voiceBackend.recognizedSpeech ? "“" + voiceBackend.recognizedSpeech + "”" : voiceBackend.personalizedGreeting
                        color: voiceBackend.recognizedSpeech ? BharatPalette.mutedSilver : BharatPalette.ivory
                        font.pixelSize: voiceBackend.recognizedSpeech ? 12 : 16
                        font.weight: voiceBackend.recognizedSpeech ? Font.Normal : Font.DemiBold
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    Text {
                        visible: voiceBackend.recognizedSpeech.length > 0 || voiceBackend.busy
                        text: voiceBackend.busy && voiceBackend.listening ? "Go ahead, I'm listening..." : voiceBackend.assistantReply
                        color: BharatPalette.ivory
                        font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }

                // Glowing animated tricolor Siri orb + tap-to-speak button
                Item {
                    Layout.fillWidth: true
                    height: 82

                    // Outer saffron breathing glow
                    Rectangle {
                        anchors.centerIn: parent
                        width: 68 + (voiceBackend.listening ? Math.min(34, voiceBackend.micLevel * 0.45) + 6 * Math.sin(win.orbPhase) : 0)
                        height: width
                        radius: width / 2
                        color: "#33FF9933"
                    }
                    // Mid green glowing ring
                    Rectangle {
                        anchors.centerIn: parent
                        width: 58 + (voiceBackend.listening ? Math.min(22, voiceBackend.micLevel * 0.30) + 5 * Math.cos(win.orbPhase * 1.3) : 0)
                        height: width
                        radius: width / 2
                        color: "transparent"
                        border.color: voiceBackend.listening ? "#CC1EA83C" : "#661EA83C"
                        border.width: 2.5
                    }
                    // Core Siri Orb button
                    Rectangle {
                        anchors.centerIn: parent
                        width: 56; height: 56; radius: 28
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: "#FF9933" }
                            GradientStop { position: 0.5; color: voiceBackend.listening ? "#FFFFFF" : "#1C2541" }
                            GradientStop { position: 1.0; color: "#138808" }
                        }
                        border.color: "#FFFFFF"
                        border.width: 1.5

                        // Live animated Siri waveform inside orb
                        Row {
                            anchors.centerIn: parent
                            spacing: 3
                            Repeater {
                                model: 5
                                delegate: Rectangle {
                                    width: 3.5; radius: 2
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: voiceBackend.listening ? "#0B132B" : "#FFFFFF"
                                    height: voiceBackend.listening
                                        ? Math.max(8, Math.min(28, 10 + voiceBackend.micLevel * 0.25 * Math.abs(Math.sin(win.orbPhase + index * 0.8))))
                                        : (index === 2 ? 18 : (index === 1 || index === 3 ? 12 : 7))
                                }
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: voiceBackend.listening ? voiceBackend.stopListening() : voiceBackend.listenOnce()
                        }
                    }

                    Text {
                        anchors.bottom: parent.bottom
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: voiceBackend.listening ? "Tap orb to stop" : "Tap orb to speak  •  " + Math.round(voiceBackend.micLevel) + "%"
                        color: BharatPalette.mutedSilver
                        font.pixelSize: 9
                    }
                }

                // Clarification chips (only visible when ambiguous!)
                Flow {
                    visible: voiceBackend.clarificationChoices.length > 0
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: voiceBackend.clarificationChoices
                        delegate: Button {
                            text: modelData.id + ". " + modelData.label
                            implicitHeight: 28
                            onClicked: voiceBackend.selectChoice(modelData.label)
                            background: Rectangle { radius: 14; color: parent.hovered ? BharatPalette.saffron : "#22325C"; border.color: BharatPalette.saffron }
                            contentItem: Text {
                                text: parent.text
                                color: parent.hovered ? BharatPalette.midnightNavy : BharatPalette.ivory
                                font.pixelSize: 11; font.weight: Font.DemiBold
                                leftPadding: 10; rightPadding: 10; verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }

                // Confirmation bar for Restart / Shutdown
                RowLayout {
                    visible: voiceBackend.needsConfirmation
                    Layout.fillWidth: true; spacing: 8
                    Text { text: "Confirm: " + voiceBackend.pendingActionLabel; color: "#FCA5A5"; font.pixelSize: 12; font.weight: Font.Bold; Layout.fillWidth: true }
                    Button { text: "Confirm"; onClicked: voiceBackend.confirmPendingAction(true) }
                    Button { text: "Cancel"; onClicked: voiceBackend.confirmPendingAction(false) }
                }

                // Optional compact type bar (toggled with "Type" button)
                RowLayout {
                    visible: win.showKeyboard
                    Layout.fillWidth: true; spacing: 6
                    TextField {
                        id: cmdField; Layout.fillWidth: true; color: BharatPalette.ivory; enabled: !voiceBackend.busy
                        placeholderText: "Ask anything (English / తెలుగు / हिन्दी)..."
                        onAccepted: { voiceBackend.runCommand(cmdField.text); cmdField.text = ""; }
                    }
                    Button {
                        text: "Ask"; enabled: !voiceBackend.busy
                        onClicked: { voiceBackend.runCommand(cmdField.text); cmdField.text = ""; }
                        background: Rectangle { radius: 6; color: BharatPalette.saffron }
                        contentItem: Text { text: parent.text; color: BharatPalette.midnightNavy; font.pixelSize: 11; font.weight: Font.Bold; leftPadding: 12; rightPadding: 12; verticalAlignment: Text.AlignVCenter }
                    }
                }

                Item { Layout.fillHeight: true }
            }

            // ============================================================
            // EXPANDED SETTINGS / OPENAI KEY / HISTORY VIEW
            // ============================================================
            ScrollView {
                visible: win.showSettings
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true

                ColumnLayout {
                    width: win.width - 40
                    spacing: 12

                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: profCol.implicitHeight + 20; radius: 10
                        color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                        ColumnLayout {
                            id: profCol; anchors.fill: parent; anchors.margins: 10; spacing: 6
                            Text { text: "Account Identity (UID " + voiceBackend.userId + ")"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 6
                                TextField { id: fullNameField; Layout.fillWidth: true; text: voiceBackend.fullName; color: BharatPalette.ivory; placeholderText: "Full name" }
                                TextField { id: prefNameField; Layout.preferredWidth: 160; text: voiceBackend.preferredName; color: BharatPalette.ivory; placeholderText: "First name" }
                                Button { text: "Save"; onClicked: voiceBackend.saveProfile(fullNameField.text, prefNameField.text) }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: vCol.implicitHeight + 20; radius: 10
                        color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                        ColumnLayout {
                            id: vCol; anchors.fill: parent; anchors.margins: 10; spacing: 6
                            Text { text: "Microphone, Wake Word & Voice Output"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold }
                            RowLayout {
                                spacing: 10
                                Text { text: "Language:"; color: BharatPalette.ivory; font.pixelSize: 11 }
                                ComboBox {
                                    Layout.preferredWidth: 180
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
                                spacing: 14
                                CheckBox { text: "Allow Mic"; checked: voiceBackend.micPermission; onToggled: voiceBackend.setMicPermission(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                                CheckBox { text: "Speak Replies"; checked: voiceBackend.ttsEnabled; onToggled: voiceBackend.setTtsEnabled(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                                CheckBox { text: "Natural Voice (gTTS)"; checked: voiceBackend.naturalTts; onToggled: voiceBackend.setNaturalTts(checked); contentItem: Text { text: parent.text; color: BharatPalette.ivory; font.pixelSize: 11; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter } }
                            }
                            CheckBox {
                                text: "Experimental hands-free 'Hey Bharat' wake word (OFF by default to prevent false opens on noise)"
                                checked: voiceBackend.wakeEnabled; onToggled: voiceBackend.setWakeEnabled(checked)
                                contentItem: Text { text: parent.text; color: BharatPalette.mutedSilver; font.pixelSize: 10; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter }
                            }
                            CheckBox {
                                text: "Single-utterance Cloud Whisper STT (recommended for accurate Indian EN / Telugu / Hindi; never continuous)"
                                checked: voiceBackend.cloudSttEnabled; onToggled: voiceBackend.setCloudSttEnabled(checked)
                                contentItem: Text { text: parent.text; color: BharatPalette.mutedSilver; font.pixelSize: 10; leftPadding: parent.indicator.width + 6; verticalAlignment: Text.AlignVCenter }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: oaiCol.implicitHeight + 20; radius: 10
                        color: BharatPalette.deepIndigo; border.color: BharatPalette.borderNavy
                        ColumnLayout {
                            id: oaiCol; anchors.fill: parent; anchors.margins: 10; spacing: 6
                            Text { text: "OpenAI API Key (Shared with Bharat AI Assistant — KDE Wallet Only)"; color: BharatPalette.saffron; font.pixelSize: 12; font.weight: Font.Bold }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 6
                                TextField { id: epField; Layout.fillWidth: true; text: voiceBackend.openaiEndpoint; color: BharatPalette.ivory }
                                TextField { id: mdlField; Layout.preferredWidth: 130; text: voiceBackend.openaiModel; color: BharatPalette.ivory }
                                Button { text: "Save Endpoint"; onClicked: voiceBackend.saveOpenAISettings(epField.text, mdlField.text) }
                            }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 6
                                TextField {
                                    id: keyField; Layout.fillWidth: true; echoMode: TextInput.Password; color: BharatPalette.ivory
                                    placeholderText: voiceBackend.hasOpenAIKey ? "Key stored securely (paste new to replace)" : "Paste new OpenAI key (sk-...)"
                                }
                                Button { text: "Save Key"; onClicked: { voiceBackend.saveOpenAIKey(keyField.text); keyField.text = ""; } }
                                Button { text: "Clear Key"; enabled: voiceBackend.hasOpenAIKey; onClicked: voiceBackend.clearOpenAIKey() }
                            }
                        }
                    }

                    Text { text: voiceBackend.settingsStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 11; wrapMode: Text.WordWrap }

                    Rectangle {
                        Layout.fillWidth: true; height: 150; radius: 8
                        color: "#090F22"; border.color: BharatPalette.borderNavy
                        ScrollView {
                            anchors.fill: parent; anchors.margins: 8; clip: true
                            TextArea { readOnly: true; wrapMode: TextArea.Wrap; text: voiceBackend.transcript; color: BharatPalette.mutedSilver; font.pixelSize: 11; background: Item {} }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "Engine: " + voiceBackend.lastEngine + "  •  Mic: " + (voiceBackend.micAvailable ? "Detected" : "Missing"); color: BharatPalette.mutedSilver; font.pixelSize: 10; Layout.fillWidth: true }
                        Button { text: "Clear History"; onClicked: voiceBackend.clearHistory() }
                    }
                }
            }
        }
    }
}
