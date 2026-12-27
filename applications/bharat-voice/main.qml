import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    width: 860
    height: 620
    minimumWidth: 680
    minimumHeight: 480
    title: "Bharat Voice Assistant — BHARAT OS"
    color: BharatPalette.midnightNavy

    property bool pulseState: false

    Timer {
        interval: 600
        repeat: true
        running: voiceBackend.listening
        onTriggered: win.pulseState = !win.pulseState
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 14

        // Header row
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                width: 44
                height: 44
                radius: 22
                color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.deepIndigo
                border.color: BharatPalette.saffron
                border.width: 2
                Label {
                    anchors.centerIn: parent
                    text: "🎙"
                    font.pixelSize: 22
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: "Bharat Voice Assistant"
                    color: BharatPalette.ivory
                    font.pixelSize: 22
                    font.weight: Font.Bold
                }
                Text {
                    text: "Offline voice commands (PocketSphinx EN) + 11-language speech reply (eSpeak NG)"
                    color: BharatPalette.mutedSilver
                    font.pixelSize: 11
                }
            }

            Button {
                text: voiceBackend.ttsEnabled ? "🔊 Voice: ON" : "🔇 Voice: OFF"
                onClicked: voiceBackend.setTtsEnabled(!voiceBackend.ttsEnabled)
                background: Rectangle {
                    radius: 6
                    color: voiceBackend.ttsEnabled ? "#1A4D2E" : BharatPalette.deepIndigo
                    border.color: voiceBackend.ttsEnabled ? BharatPalette.indianGreenBright : BharatPalette.borderNavy
                }
                contentItem: Text {
                    text: parent.text
                    color: BharatPalette.ivory
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 10
                    rightPadding: 10
                }
            }
        }

        // Voice reply language + test + clear row
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Text {
                text: "Reply voice:"
                color: BharatPalette.mutedSilver
                font.pixelSize: 12
            }

            ComboBox {
                id: langBox
                Layout.preferredWidth: 200
                model: voiceBackend.languages
                textRole: "label"
                valueRole: "code"
                Component.onCompleted: {
                    for (var i = 0; i < voiceBackend.languages.length; i++) {
                        if (voiceBackend.languages[i].code === voiceBackend.voiceLang) {
                            currentIndex = i;
                            break;
                        }
                    }
                }
                onActivated: {
                    if (currentIndex >= 0) {
                        voiceBackend.setVoiceLang(voiceBackend.languages[currentIndex].code);
                    }
                }
            }

            Button {
                text: "▶ Test Voice"
                enabled: voiceBackend.ttsAvailable && !voiceBackend.busy
                onClicked: voiceBackend.testVoice()
            }

            Item { Layout.fillWidth: true }

            Button {
                text: "Clear"
                onClicked: voiceBackend.clearTranscript()
            }
        }

        // Main microphone control card
        Rectangle {
            Layout.fillWidth: true
            height: 112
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
                    width: 72
                    height: 72
                    radius: 36
                    color: voiceBackend.listening
                        ? (win.pulseState ? "#FF6B1A" : BharatPalette.saffron)
                        : (micMa.containsMouse ? "#FF9933" : "#1F355A")
                    border.color: voiceBackend.listening ? "#FFFFFF" : BharatPalette.saffron
                    border.width: 2

                    Label {
                        anchors.centerIn: parent
                        text: voiceBackend.listening ? "⏹" : "🎤"
                        font.pixelSize: 30
                    }

                    MouseArea {
                        id: micMa
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (voiceBackend.listening) {
                                voiceBackend.stopListening();
                            } else {
                                voiceBackend.listenOnce();
                            }
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Text {
                        text: voiceBackend.listening ? "Listening..." : (voiceBackend.busy ? "Working..." : "Click the mic to speak (5s)")
                        color: BharatPalette.ivory
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: voiceBackend.status
                        color: voiceBackend.listening ? BharatPalette.saffron : BharatPalette.mutedSilver
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }
            }
        }

        // Quick one-click offline commands
        Flow {
            Layout.fillWidth: true
            spacing: 8

            Repeater {
                model: [
                    "What time is it",
                    "Today's date",
                    "Battery status",
                    "RAM usage",
                    "Storage status",
                    "Open Bharat PC",
                    "Open Browser",
                    "Open Settings",
                    "Volume up",
                    "Mute"
                ]
                delegate: Button {
                    text: modelData
                    enabled: !voiceBackend.busy
                    implicitHeight: 30
                    onClicked: voiceBackend.runCommand(modelData)
                    background: Rectangle {
                        radius: 15
                        color: parent.hovered ? "#2A4575" : BharatPalette.deepIndigo
                        border.color: parent.hovered ? BharatPalette.saffron : BharatPalette.borderNavy
                    }
                    contentItem: Text {
                        text: parent.text
                        color: BharatPalette.ivory
                        font.pixelSize: 11
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        leftPadding: 12
                        rightPadding: 12
                    }
                }
            }
        }

        // Transcript area
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 10
            color: BharatPalette.deepIndigo
            border.color: BharatPalette.borderNavy

            ScrollView {
                anchors.fill: parent
                anchors.margins: 10
                clip: true

                TextArea {
                    readOnly: true
                    wrapMode: TextArea.Wrap
                    text: voiceBackend.transcript
                    color: BharatPalette.ivory
                    font.pixelSize: 13
                    background: Item {}
                }
            }
        }

        // Typed command fallback
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            TextField {
                id: cmdField
                Layout.fillWidth: true
                color: BharatPalette.ivory
                enabled: !voiceBackend.busy
                placeholderText: voiceBackend.busy ? "Processing..." : "Type a command or question (e.g., Open Bharat PC, Battery status)..."
                onAccepted: {
                    voiceBackend.runCommand(cmdField.text);
                    cmdField.text = "";
                }
            }

            Button {
                text: voiceBackend.busy ? "Working..." : "Run"
                enabled: !voiceBackend.busy
                onClicked: {
                    voiceBackend.runCommand(cmdField.text);
                    cmdField.text = "";
                }
                background: Rectangle {
                    radius: 6
                    color: parent.hovered ? "#FF8A1F" : BharatPalette.saffron
                }
                contentItem: Text {
                    text: parent.text
                    color: BharatPalette.midnightNavy
                    font.pixelSize: 13
                    font.weight: Font.Bold
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 16
                    rightPadding: 16
                }
            }
        }
    }
}
