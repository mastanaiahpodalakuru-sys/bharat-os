import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0B132B"

    readonly property bool isCompact: root.width < 800 || root.height < 600
    readonly property bool isMedium: !isCompact && (root.width < 1200 || root.height < 720)
    readonly property string fontFamily: config.font || "Noto Sans"

    Image {
        anchors.fill: parent
        source: config.background || "background.png"
        fillMode: Image.PreserveAspectCrop
    }

    // Subtle Midnight Navy vignette
    Rectangle {
        anchors.fill: parent
        color: "#660B132B"
    }

    // Top bar: reserved band so the clock can never overlap the login card
    Item {
        id: topBar
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: root.isCompact ? 48 : (root.isMedium ? 76 : 104)

        Row {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            anchors.rightMargin: root.isCompact ? 16 : 36
            spacing: 12
            visible: root.isCompact

            Text {
                id: compactDateText
                anchors.baseline: compactClockText.baseline
                color: "#A9B4C9"
                font.family: root.fontFamily
                font.pixelSize: 12
                text: Qt.formatDate(new Date(), "ddd, dd MMM yyyy")
            }
            Text {
                id: compactClockText
                color: "#F4F6F9"
                font.family: root.fontFamily
                font.pixelSize: 20
                font.weight: Font.DemiBold
                text: Qt.formatTime(new Date(), "hh:mm AP")
            }
        }

        Column {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            anchors.rightMargin: root.isMedium ? 28 : 40
            spacing: 2
            visible: !root.isCompact

            Text {
                id: clockText
                anchors.right: parent.right
                color: "#F4F6F9"
                font.family: root.fontFamily
                font.pixelSize: root.isMedium ? 32 : 44
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignRight
                text: Qt.formatTime(new Date(), "hh:mm AP")
            }
            Text {
                id: dateText
                anchors.right: parent.right
                color: "#A9B4C9"
                font.family: root.fontFamily
                font.pixelSize: root.isMedium ? 13 : 16
                horizontalAlignment: Text.AlignRight
                text: Qt.formatDate(new Date(), "dddd, dd MMMM yyyy")
            }
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            var now = new Date()
            clockText.text = Qt.formatTime(now, "hh:mm AP")
            dateText.text = Qt.formatDate(now, "dddd, dd MMMM yyyy")
            compactClockText.text = Qt.formatTime(now, "hh:mm AP")
            compactDateText.text = Qt.formatDate(now, "ddd, dd MMM yyyy")
        }
    }

    // Bottom bar: reserved band so power buttons never overlap the login card or session selector
    Item {
        id: bottomBar
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        height: root.isCompact ? 46 : 64

        Text {
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: root.isCompact ? 14 : 28
            text: "Made in India. Designed for Everyone."
            color: "#8E9BB5"
            font.family: root.fontFamily
            font.pixelSize: root.isCompact ? 10 : 12
            visible: root.width >= 560
        }

        Row {
            id: powerRow
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            anchors.rightMargin: root.isCompact ? 12 : 32
            spacing: root.isCompact ? 8 : 12

            Repeater {
                model: [
                    { label: "Sleep", action: "suspend", canShow: function() { return sddm.canSuspend } },
                    { label: "Restart", action: "reboot", canShow: function() { return sddm.canReboot } },
                    { label: "Shut Down", action: "powerOff", canShow: function() { return sddm.canPowerOff } }
                ]

                delegate: Button {
                    id: pwrBtn
                    text: modelData.label
                    visible: modelData.canShow()
                    implicitHeight: root.isCompact ? 28 : 34
                    leftPadding: root.isCompact ? 10 : 14
                    rightPadding: root.isCompact ? 10 : 14
                    onClicked: {
                        if (modelData.action === "suspend") sddm.suspend()
                        else if (modelData.action === "reboot") sddm.reboot()
                        else if (modelData.action === "powerOff") sddm.powerOff()
                    }
                    contentItem: Text {
                        text: pwrBtn.text
                        color: "#F4F6F9"
                        font.family: root.fontFamily
                        font.pixelSize: root.isCompact ? 11 : 12
                        font.weight: Font.Medium
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        radius: 6
                        color: pwrBtn.down ? "#2B3A67" : (pwrBtn.hovered ? "#24325B" : "#CC1C2541")
                        border.color: pwrBtn.activeFocus ? "#FF9933" : "#3E4E7A"
                        border.width: 1
                    }
                }
            }
        }
    }

    // Center content area strictly between topBar and bottomBar
    Item {
        id: centerArea
        anchors.top: topBar.bottom
        anchors.bottom: bottomBar.top
        anchors.left: parent.left
        anchors.right: parent.right

        Rectangle {
            id: loginCard
            width: Math.min(420, Math.max(300, root.width - (root.isCompact ? 48 : 80)))
            height: Math.min(root.isCompact ? 344 : (root.isMedium ? 410 : 448), Math.max(260, centerArea.height - 16))
            radius: root.isCompact ? 14 : 18
            anchors.centerIn: parent
            color: config.cardColor || "#D90B132B"
            border.color: config.cardBorder || "#33416B"
            border.width: 1.5

            // Top Tricolor accent stripe inside card
            Row {
                anchors.top: parent.top
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.topMargin: root.isCompact ? 10 : 16
                spacing: 6
                Rectangle { width: root.isCompact ? 48 : 64; height: 4; radius: 2; color: "#FF9933" }
                Rectangle { width: root.isCompact ? 48 : 64; height: 4; radius: 2; color: "#F4F6F9" }
                Rectangle { width: root.isCompact ? 48 : 64; height: 4; radius: 2; color: "#138808" }
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.leftMargin: root.isCompact ? 22 : 32
                anchors.rightMargin: root.isCompact ? 22 : 32
                anchors.topMargin: root.isCompact ? 24 : 38
                anchors.bottomMargin: root.isCompact ? 16 : 26
                spacing: root.isCompact ? 8 : 13

                Image {
                    Layout.alignment: Qt.AlignHCenter
                    source: config.logo || "logo.png"
                    Layout.preferredWidth: root.isCompact ? 52 : (root.isMedium ? 68 : 80)
                    Layout.preferredHeight: root.isCompact ? 52 : (root.isMedium ? 68 : 80)
                    fillMode: Image.PreserveAspectFit
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: "BHARAT OS"
                    color: "#F4F6F9"
                    font.family: root.fontFamily
                    font.pixelSize: root.isCompact ? 17 : 22
                    font.weight: Font.Bold
                    font.letterSpacing: 3
                }

                ComboBox {
                    id: userSelector
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.isCompact ? 34 : 40
                    model: userModel
                    currentIndex: userModel.lastIndex
                    textRole: "name"
                    font.family: root.fontFamily
                    font.pixelSize: root.isCompact ? 13 : 14

                    contentItem: Text {
                        leftPadding: 12
                        rightPadding: userSelector.indicator.width + 8
                        text: userSelector.displayText
                        font: userSelector.font
                        color: "#F4F6F9"
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                    }
                    background: Rectangle {
                        radius: 8
                        color: "#1C2541"
                        border.color: userSelector.activeFocus ? "#FF9933" : "#33416B"
                        border.width: 1
                    }
                    popup: Popup {
                        y: userSelector.height + 2
                        width: userSelector.width
                        padding: 2
                        contentItem: ListView {
                            clip: true
                            implicitHeight: contentHeight
                            model: userSelector.popup.visible ? userSelector.delegateModel : null
                            currentIndex: userSelector.highlightedIndex
                        }
                        background: Rectangle {
                            radius: 6
                            color: "#141D38"
                            border.color: "#33416B"
                        }
                    }
                    delegate: ItemDelegate {
                        width: userSelector.width - 4
                        contentItem: Text {
                            text: name
                            color: "#F4F6F9"
                            font: userSelector.font
                            elide: Text.ElideRight
                            verticalAlignment: Text.AlignVCenter
                        }
                        highlighted: userSelector.highlightedIndex === index
                        background: Rectangle {
                            radius: 4
                            color: highlighted ? "#2B3A67" : "transparent"
                        }
                    }
                }

                TextField {
                    id: passwordField
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.isCompact ? 36 : 42
                    placeholderText: "Enter Password"
                    echoMode: TextInput.Password
                    focus: true
                    color: "#F4F6F9"
                    placeholderTextColor: "#A9B4C9"
                    font.family: root.fontFamily
                    font.pixelSize: root.isCompact ? 13 : 14
                    leftPadding: 12
                    background: Rectangle {
                        radius: 8
                        color: "#1C2541"
                        border.width: passwordField.activeFocus ? 2 : 1
                        border.color: passwordField.activeFocus ? "#FF9933" : "#33416B"
                    }
                    Keys.onReturnPressed: sddm.login(userSelector.currentText, passwordField.text, sessionSelector.currentIndex)
                    Keys.onEnterPressed: sddm.login(userSelector.currentText, passwordField.text, sessionSelector.currentIndex)
                }

                Text {
                    id: errorLabel
                    Layout.fillWidth: true
                    Layout.preferredHeight: errorLabel.text.length > 0 ? implicitHeight : (root.isCompact ? 4 : 10)
                    horizontalAlignment: Text.AlignHCenter
                    color: "#FFB366"
                    font.family: root.fontFamily
                    font.pixelSize: root.isCompact ? 11 : 12
                    wrapMode: Text.WordWrap
                    text: ""
                }

                Button {
                    id: loginBtn
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.isCompact ? 36 : 42
                    text: "Sign In"
                    onClicked: sddm.login(userSelector.currentText, passwordField.text, sessionSelector.currentIndex)
                    contentItem: Text {
                        text: loginBtn.text
                        color: "#FFFFFF"
                        font.family: root.fontFamily
                        font.pixelSize: root.isCompact ? 13 : 15
                        font.weight: Font.DemiBold
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        radius: 8
                        color: loginBtn.hovered ? "#1EA83C" : "#138808"
                        border.color: "#FF9933"
                        border.width: loginBtn.activeFocus ? 2 : 0
                    }
                }

                ComboBox {
                    id: sessionSelector
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.isCompact ? 32 : 36
                    model: sessionModel
                    currentIndex: sessionModel.lastIndex
                    textRole: "name"
                    font.family: root.fontFamily
                    font.pixelSize: root.isCompact ? 11 : 12

                    contentItem: Text {
                        leftPadding: 12
                        rightPadding: sessionSelector.indicator.width + 8
                        text: sessionSelector.displayText
                        font: sessionSelector.font
                        color: "#D8E0EF"
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                    }
                    background: Rectangle {
                        radius: 8
                        color: "#151E3A"
                        border.color: sessionSelector.activeFocus ? "#FF9933" : "#33416B"
                        border.width: 1
                    }
                    popup: Popup {
                        y: sessionSelector.height + 2
                        width: sessionSelector.width
                        padding: 2
                        contentItem: ListView {
                            clip: true
                            implicitHeight: contentHeight
                            model: sessionSelector.popup.visible ? sessionSelector.delegateModel : null
                            currentIndex: sessionSelector.highlightedIndex
                        }
                        background: Rectangle {
                            radius: 6
                            color: "#141D38"
                            border.color: "#33416B"
                        }
                    }
                    delegate: ItemDelegate {
                        width: sessionSelector.width - 4
                        contentItem: Text {
                            text: name
                            color: "#F4F6F9"
                            font: sessionSelector.font
                            elide: Text.ElideRight
                            verticalAlignment: Text.AlignVCenter
                        }
                        highlighted: sessionSelector.highlightedIndex === index
                        background: Rectangle {
                            radius: 4
                            color: highlighted ? "#2B3A67" : "transparent"
                        }
                    }
                }
            }
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            errorLabel.text = "Incorrect password. Please try again."
            passwordField.text = ""
            passwordField.focus = true
        }
    }
}
