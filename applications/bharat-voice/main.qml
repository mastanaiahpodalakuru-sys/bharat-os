import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    width: 900
    height: 660
    minimumWidth: 700
    minimumHeight: 500
    title: "Bharat Voice Assistant — BHARAT OS"
    color: BharatPalette.midnightNavy

    property bool pulseState: false

    // Pop window to front automatically whenever "Hey Bharat" wake word triggers
    Connections {
        target: voiceBackend
        function onWakeActivated() {
            win.show();
            win.raise();
            win.requestActivate();
        }
    }

    Timer {
        interval: 550
        repeat: true
        running: voiceBackend.listening
        onTriggered: win.pulseState = !win.pulseState
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 22
        spacing: 12

        // Header row
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            // Vector emblem circle (no emoji font dependency!)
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
                    text: "Bharat Voice Assistant"
                    color: BharatPalette.ivory
                    font.pixelSize: 22
                    font.weight: Font.Bold
                }
                Text {
                    text: "Say \"Hey Bharat\" to activate  •  Engine: " + voiceBackend.lastEngine
                    color: BharatPalette.mutedSilver
                    font.pixelSize: 11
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
                    text: parent.text
                    color: BharatPalette.ivory
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 10
                    rightPadding: 10
                }
            }

            Button {
                text: voiceBackend.ttsEnabled ? "Voice: ON" : "Voice: OFF"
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

        // Voice settings row
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Text { text: "Reply voice:"; color: BharatPalette.mutedSilver; font.pixelSize: 12 }

            ComboBox {
                id: langBox
                Layout.preferredWidth: 185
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

            CheckBox {
                text: "Natural Voice (online)"
                checked: voiceBackend.naturalTts
                onToggled: voiceBackend.setNaturalTts(checked)
                contentItem: Text {
                    text: parent.text
                    color: BharatPalette.ivory
                    font.pixelSize: 11
                    leftPadding: parent.indicator.width + 6
                    verticalAlignment: Text.AlignVCenter
                }
            }

            Button {
                text: "Test Voice"
                enabled: voiceBackend.ttsAvailable && !voiceBackend.busy
                onClicked: voiceBackend.testVoice()
            }

            Button {
                text: "Check Mic"
                enabled: !voiceBackend.busy
                onClicked: voiceBackend.refreshMic()
            }

            Item { Layout.fillWidth: true }

            Button {
                text: "Clear"
                onClicked: voiceBackend.clearTranscript()
            }
        }

        // Main microphone control card with real vector mic + live level meter
        Rectangle {
            Layout.fillWidth: true
            height: 118
            radius: 12
            color: BharatPalette.deepIndigo
            border.color: voiceBackend.listening ? BharatPalette.saffron : (voiceBackend.wakeEnabled && voiceBackend.micAvailable ? "#2B5B8C" : BharatPalette.borderNavy)
            border.width: voiceBackend.listening ? 2 : 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                spacing: 20

                Rectangle {
                    width: 74
                    height: 74
                    radius: 37
                    color: voiceBackend.listening
                        ? (win.pulseState ? "#FF6B1A" : BharatPalette.saffron)
                        : (micMa.containsMouse ? "#FF9933" : "#1F355A")
                    border.color: voiceBackend.listening ? "#FFFFFF" : BharatPalette.saffron
                    border.width: 2

                    // Crisp vector mic (or stop square while recording)
                    Item {
                        anchors.centerIn: parent
                        width: 30
                        height: 36

                        Rectangle {
                            visible: voiceBackend.listening
                            width: 18
                            height: 18
                            radius: 3
                            color: "#FFFFFF"
                            anchors.centerIn: parent
                        }

                        Item {
                            visible: !voiceBackend.listening
                            anchors.fill: parent
                            // Mic capsule
                            Rectangle {
                                width: 14
                                height: 22
                                radius: 7
                                color: "#FFFFFF"
                                anchors.horizontalCenter: parent.horizontalCenter
                                y: 2
                            }
                            // U-holder arc
                            Rectangle {
                                width: 24
                                height: 14
                                radius: 12
                                color: "transparent"
                                border.color: "#FFFFFF"
                                border.width: 2.5
                                anchors.horizontalCenter: parent.horizontalCenter
                                y: 14
                            }
                            // Stem + base
                            Rectangle { width: 2.5; height: 7; color: "#FFFFFF"; anchors.horizontalCenter: parent.horizontalCenter; y: 27 }
                            Rectangle { width: 14; height: 2.5; radius: 1; color: "#FFFFFF"; anchors.horizontalCenter: parent.horizontalCenter; y: 33 }
                        }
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
                    spacing: 6
                    Text {
                        text: voiceBackend.listening
                            ? "Listening (speak your command)..."
                            : (voiceBackend.busy ? "Working..." : "Say \"Hey Bharat\" or click the mic (5s)")
                        color: BharatPalette.ivory
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: voiceBackend.status
                        color: voiceBackend.listening ? BharatPalette.saffron : (voiceBackend.micAvailable ? BharatPalette.mutedSilver : "#FFB74D")
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    // Live Mic Level Bar
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Text { text: "Mic level:"; color: BharatPalette.mutedSilver; font.pixelSize: 10 }
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.maximumWidth: 260
                            height: 6
                            radius: 3
                            color: "#0F1D36"
                            Rectangle {
                                height: parent.height
                                radius: 3
                                width: parent.width * Math.min(1.0, Math.max(0.0, voiceBackend.micLevel / 100.0))
                                color: voiceBackend.micLevel > 5 ? BharatPalette.indianGreenBright : BharatPalette.saffron
                            }
                        }
                        Text {
                            text: Math.round(voiceBackend.micLevel) + "%"
                            color: BharatPalette.mutedSilver
                            font.pixelSize: 10
                        }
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
                placeholderText: voiceBackend.busy ? "Processing..." : "Type a command or question (e.g., Hey Bharat open Bharat PC)..."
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
