import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    visible: true
    width: 1020
    height: 620
    minimumWidth: 760
    minimumHeight: 460
    title: "Bharat PC"
    color: "#FFFFFF"

    property string sidebarBg: "#F7F8FA"
    property string borderCol: "#E3E6EC"
    property string textPrimary: "#1B2330"
    property string textMuted: "#5E6B7D"
    property string accentBlue: "#0078D4"
    property string accentDanger: "#D13438"
    property string hoverBg: "#EEF3FA"
    property string activeBg: "#E1EEFA"

    function folderEmoji(kind) {
        if (kind === "desktop")   return "🖥️";
        if (kind === "documents") return "📄";
        if (kind === "downloads") return "⬇️";
        if (kind === "music")     return "🎵";
        if (kind === "pictures")  return "🖼️";
        if (kind === "videos")    return "🎬";
        return "📁";
    }

    function driveEmoji(kind) {
        if (kind === "os")      return "💻";
        if (kind === "usb")     return "🔌";
        if (kind === "optical") return "💿";
        return "💾";
    }

    header: ToolBar {
        height: 46
        background: Rectangle {
            color: "#F3F5F8"
            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: 1
                color: win.borderCol
            }
        }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 12
            anchors.rightMargin: 12
            spacing: 8

            Rectangle {
                Layout.fillWidth: true
                height: 30
                radius: 5
                color: "#FFFFFF"
                border.color: win.borderCol
                border.width: 1

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    spacing: 6
                    Label {
                        text: "💻"
                        font.pixelSize: 14
                    }
                    Label {
                        text: "Bharat PC"
                        color: win.textPrimary
                        font.pixelSize: 13
                        font.weight: Font.Medium
                    }
                }
            }

            Button {
                text: "⟳ Refresh"
                font.pixelSize: 12
                implicitHeight: 30
                onClicked: pcBackend.refresh()
                background: Rectangle {
                    radius: 5
                    color: parent.hovered ? "#E5EAF2" : "#FFFFFF"
                    border.color: win.borderCol
                }
                contentItem: Text {
                    text: parent.text
                    color: win.textPrimary
                    font: parent.font
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 10
                    rightPadding: 10
                }
            }

            Button {
                text: "Open Home"
                font.pixelSize: 12
                implicitHeight: 30
                onClicked: pcBackend.openHome()
                background: Rectangle {
                    radius: 5
                    color: parent.hovered ? "#0067B8" : win.accentBlue
                }
                contentItem: Text {
                    text: parent.text
                    color: "#FFFFFF"
                    font: parent.font
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 12
                    rightPadding: 12
                }
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // Left navigation pane (Windows "This PC" style)
        Rectangle {
            Layout.preferredWidth: 210
            Layout.fillHeight: true
            color: win.sidebarBg

            Rectangle {
                anchors.right: parent.right
                width: 1
                height: parent.height
                color: win.borderCol
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 8
                spacing: 2

                // Bharat PC active row
                Rectangle {
                    Layout.fillWidth: true
                    height: 34
                    radius: 5
                    color: win.activeBg
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        spacing: 8
                        Label { text: "💻"; font.pixelSize: 15 }
                        Label {
                            text: "Bharat PC"
                            color: win.textPrimary
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                        }
                        Item { Layout.fillWidth: true }
                    }
                }

                Item { height: 6 }

                Repeater {
                    model: pcBackend.folders
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        height: 30
                        radius: 5
                        color: sideHover.containsMouse ? win.hoverBg : "transparent"

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            spacing: 8
                            Label { text: win.folderEmoji(modelData.kind); font.pixelSize: 13 }
                            Label {
                                text: modelData.name
                                color: win.textPrimary
                                font.pixelSize: 12
                            }
                            Item { Layout.fillWidth: true }
                        }
                        MouseArea {
                            id: sideHover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: pcBackend.openPath(modelData.path)
                        }
                    }
                }

                // Wastebin link
                Rectangle {
                    Layout.fillWidth: true
                    height: 30
                    radius: 5
                    color: trashHover.containsMouse ? win.hoverBg : "transparent"
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 14
                        spacing: 8
                        Label { text: "🗑️"; font.pixelSize: 13 }
                        Label { text: "Wastebin"; color: win.textPrimary; font.pixelSize: 12 }
                        Item { Layout.fillWidth: true }
                    }
                    MouseArea {
                        id: trashHover
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: pcBackend.openPath("trash:/")
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    Layout.topMargin: 8
                    Layout.bottomMargin: 6
                    color: win.borderCol
                }

                Label {
                    text: "Drives"
                    color: win.textMuted
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    leftPadding: 10
                }

                Repeater {
                    model: pcBackend.drives
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        height: 30
                        radius: 5
                        color: drvSideHover.containsMouse ? win.hoverBg : "transparent"
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 8
                            spacing: 8
                            Label { text: win.driveEmoji(modelData.kind); font.pixelSize: 13 }
                            Label {
                                text: modelData.name
                                color: win.textPrimary
                                font.pixelSize: 12
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                        MouseArea {
                            id: drvSideHover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: pcBackend.openPath(modelData.mountpoint)
                        }
                    }
                }

                Item { Layout.fillHeight: true }
            }
        }

        // Main content area: Folders + Devices and drives
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            ColumnLayout {
                width: Math.max(win.width - 246, 480)
                x: 20
                y: 16
                spacing: 14

                // Folders header
                Label {
                    text: "Folders (" + pcBackend.folders.length + ")"
                    color: "#224A7A"
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 12

                    Repeater {
                        model: pcBackend.folders
                        delegate: Rectangle {
                            width: 175
                            height: 62
                            radius: 6
                            color: folderMa.containsMouse ? win.hoverBg : "#FFFFFF"
                            border.color: folderMa.containsMouse ? "#9EC5EC" : "transparent"
                            border.width: 1

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 10
                                Rectangle {
                                    width: 40
                                    height: 40
                                    radius: 8
                                    color: "#FFF4CC"
                                    Label {
                                        anchors.centerIn: parent
                                        text: win.folderEmoji(modelData.kind)
                                        font.pixelSize: 22
                                    }
                                }
                                Label {
                                    text: modelData.name
                                    color: win.textPrimary
                                    font.pixelSize: 13
                                    Layout.fillWidth: true
                                    elide: Text.ElideRight
                                }
                            }

                            MouseArea {
                                id: folderMa
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: pcBackend.openPath(modelData.path)
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: win.borderCol
                    Layout.topMargin: 4
                }

                // Devices and drives header
                Label {
                    text: "Devices and drives (" + pcBackend.drives.length + ")"
                    color: "#224A7A"
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 14

                    Repeater {
                        model: pcBackend.drives
                        delegate: Rectangle {
                            width: 265
                            height: 76
                            radius: 6
                            color: drvMa.containsMouse ? win.hoverBg : "#FFFFFF"
                            border.color: drvMa.containsMouse ? "#9EC5EC" : win.borderCol
                            border.width: 1

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 12

                                Label {
                                    text: win.driveEmoji(modelData.kind)
                                    font.pixelSize: 30
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 4

                                    RowLayout {
                                        Layout.fillWidth: true
                                        Label {
                                            text: modelData.name
                                            color: win.textPrimary
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }
                                        Label {
                                            text: modelData.fstype
                                            color: win.textMuted
                                            font.pixelSize: 10
                                        }
                                    }

                                    // Windows-style drive capacity bar
                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 12
                                        radius: 2
                                        color: "#E6E8EC"
                                        border.color: "#C5CBD4"
                                        border.width: 1

                                        Rectangle {
                                            height: parent.height - 2
                                            y: 1
                                            x: 1
                                            radius: 1
                                            width: Math.max(0, (parent.width - 2) * modelData.usedRatio)
                                            color: modelData.isCritical ? win.accentDanger : win.accentBlue
                                        }
                                    }

                                    Label {
                                        text: modelData.subtitle
                                        color: win.textMuted
                                        font.pixelSize: 11
                                    }
                                }
                            }

                            MouseArea {
                                id: drvMa
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: pcBackend.openPath(modelData.mountpoint)
                            }
                        }
                    }
                }

                Item { height: 24 }
            }
        }
    }
}
