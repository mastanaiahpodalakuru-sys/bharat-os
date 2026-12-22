import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

ApplicationWindow {
    id: win
    visible: true
    width: 1040
    height: 660
    minimumWidth: 640
    minimumHeight: 440
    title: "Bharat Hardware & Driver Center — BHARAT OS"
    color: "#0B132B"

    readonly property color copper: "#D97736"
    readonly property color indianGreen: "#138808"
    readonly property color cardBg: "#121C3A"
    readonly property color cardBorder: "#2D3C66"
    readonly property var sections: [
        "Overview", "Graphics", "Network", "Audio", "Storage",
        "Bluetooth", "Printers", "Firmware", "Diagnostics", "System Report"
    ]

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Top copper / tricolor brand strip
        Row {
            Layout.fillWidth: true
            Layout.preferredHeight: 4
            Rectangle { width: parent.width / 3; height: 4; color: "#D97736" }
            Rectangle { width: parent.width / 3; height: 4; color: "#F4F6F9" }
            Rectangle { width: parent.width / 3; height: 4; color: "#138808" }
        }

        // Header
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 68
            color: "#0F1936"

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                spacing: 12

                Image {
                    source: BharatAppIcon
                    Layout.preferredWidth: 36
                    Layout.preferredHeight: 36
                    fillMode: Image.PreserveAspectFit
                    visible: BharatAppIcon !== ""
                }

                ColumnLayout {
                    spacing: 2
                    Text {
                        text: "BHARAT Hardware & Driver Center"
                        color: "#F4F6F9"
                        font.pixelSize: 18
                        font.weight: Font.Bold
                    }
                    Text {
                        text: hwBackend.statusText
                        color: "#A9B4C9"
                        font.pixelSize: 12
                    }
                }

                Item { Layout.fillWidth: true }

                Button {
                    text: "Refresh"
                    onClicked: hwBackend.refresh()
                    contentItem: Text {
                        text: parent.text
                        color: "#F4F6F9"
                        font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        radius: 6
                        color: parent.hovered ? "#24325B" : "#1C2541"
                        border.color: win.copper
                        border.width: 1
                    }
                }
            }
        }

        // Main Split Area
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            // Sidebar navigation (10 sections)
            Rectangle {
                Layout.preferredWidth: win.width < 760 ? 150 : 200
                Layout.fillHeight: true
                color: "#0E1730"

                ListView {
                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: 4
                    model: win.sections
                    delegate: Button {
                        width: ListView.view.width
                        height: 36
                        text: modelData
                        onClicked: hwBackend.selectSection(modelData)
                        contentItem: Text {
                            leftPadding: 10
                            text: parent.text
                            color: hwBackend.currentSection === modelData ? "#FFFFFF" : "#CBD5E1"
                            font.pixelSize: 13
                            font.weight: hwBackend.currentSection === modelData ? Font.DemiBold : Font.Normal
                            verticalAlignment: Text.AlignVCenter
                        }
                        background: Rectangle {
                            radius: 6
                            color: hwBackend.currentSection === modelData ? "#1F2E56" : (parent.hovered ? "#172344" : "transparent")
                            border.color: hwBackend.currentSection === modelData ? win.copper : "transparent"
                            border.width: 1
                        }
                    }
                }
            }

            // Content card
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 16
                    radius: 10
                    color: win.cardBg
                    border.color: win.cardBorder
                    border.width: 1

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Text {
                            text: hwBackend.currentSection
                            color: win.copper
                            font.pixelSize: 16
                            font.weight: Font.Bold
                        }

                        ScrollView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true

                            TextArea {
                                readOnly: true
                                text: hwBackend.detailText
                                color: "#F4F6F9"
                                font.family: "monospace"
                                font.pixelSize: 13
                                wrapMode: TextEdit.Wrap
                                background: Rectangle { color: "transparent" }
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            visible: hwBackend.currentSection === "System Report"

                            Button {
                                text: "Export JSON Report"
                                onClicked: hwBackend.exportReport("json")
                                contentItem: Text {
                                    text: parent.text
                                    color: "#FFFFFF"
                                    font.pixelSize: 13
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                                background: Rectangle {
                                    radius: 6
                                    color: parent.hovered ? "#1EA83C" : win.indianGreen
                                }
                            }

                            Button {
                                text: "Export PDF Report"
                                onClicked: hwBackend.exportReport("pdf")
                                contentItem: Text {
                                    text: parent.text
                                    color: "#FFFFFF"
                                    font.pixelSize: 13
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                                background: Rectangle {
                                    radius: 6
                                    color: parent.hovered ? "#E68A4A" : win.copper
                                }
                            }

                            Text {
                                Layout.fillWidth: true
                                text: hwBackend.exportMessage
                                color: "#86EFAC"
                                font.pixelSize: 12
                                elide: Text.ElideMiddle
                            }
                        }
                    }
                }
            }
        }
    }
}
