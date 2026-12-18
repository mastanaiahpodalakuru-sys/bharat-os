import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 960
    height: 620
    visible: true
    title: "Bharat System Monitor — BHARAT OS"
    color: BharatPalette.midnightNavy

    property int tabIndex: 0
    property string actionStatus: ""

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 16

            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 38
                    Layout.preferredHeight: 38
                    fillMode: Image.PreserveAspectFit
                }
                Text {
                    text: "Bharat System Monitor"
                    color: BharatPalette.ivory
                    font.pixelSize: 24
                    font.weight: Font.Bold
                    Layout.fillWidth: true
                }
                Button { text: "Refresh Now"; onClicked: monitorBackend.refresh() }
            }

            // Telemetry Cards
            RowLayout {
                Layout.fillWidth: true
                spacing: 12

                Repeater {
                    model: [
                        { label: "CPU Usage", val: monitorBackend.cpuPercent, accent: BharatPalette.saffron },
                        { label: "Memory (RAM)", val: monitorBackend.memoryText, accent: BharatPalette.ivory },
                        { label: "Root Disk (/)", val: monitorBackend.diskText, accent: BharatPalette.indianGreenBright },
                        { label: "Network I/O", val: monitorBackend.networkText, accent: BharatPalette.saffron }
                    ]
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 86
                        radius: 10
                        color: BharatPalette.deepIndigo
                        border.color: BharatPalette.borderNavy

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 4
                            Text { text: modelData.label; color: BharatPalette.mutedSilver; font.pixelSize: 12 }
                            Text { text: modelData.val; color: modelData.accent; font.pixelSize: 18; font.weight: Font.Bold }
                        }
                    }
                }
            }

            // Tab Switcher + Kill PID Box
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Button { text: "Top Processes"; highlighted: tabIndex === 0; onClicked: tabIndex = 0 }
                Button { text: "systemd Services"; highlighted: tabIndex === 1; onClicked: tabIndex = 1 }
                Item { Layout.fillWidth: true }
                TextField {
                    id: pidInput
                    placeholderText: "PID"
                    color: BharatPalette.ivory
                    Layout.preferredWidth: 100
                    validator: IntValidator { bottom: 2 }
                }
                Button {
                    text: "End Process (SIGTERM)"
                    onClicked: {
                        if (pidInput.text.length > 0) {
                            actionStatus = monitorBackend.terminateProcess(parseInt(pidInput.text))
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 8
                color: BharatPalette.deepIndigo
                border.color: BharatPalette.borderNavy

                StackLayout {
                    anchors.fill: parent
                    anchors.margins: 8
                    currentIndex: tabIndex

                    ScrollView {
                        TextArea {
                            readOnly: true
                            font.family: "Noto Sans Mono"
                            font.pixelSize: 12
                            text: monitorBackend.processesText
                            color: BharatPalette.ivory
                            background: Item {}
                        }
                    }

                    ScrollView {
                        TextArea {
                            readOnly: true
                            font.family: "Noto Sans Mono"
                            font.pixelSize: 12
                            text: monitorBackend.servicesText
                            color: BharatPalette.ivory
                            background: Item {}
                        }
                    }
                }
            }

            Text {
                text: actionStatus
                color: BharatPalette.saffron
                font.pixelSize: 12
            }
        }
    }
}
