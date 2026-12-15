import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0B132B"

    Image {
        anchors.fill: parent
        source: config.background || "background.png"
        fillMode: Image.PreserveAspectCrop
    }

    // Subtle Midnight Navy vignette
    Rectangle {
        anchors.fill: parent
        color: "#550B132B"
    }

    // Top-right clock & date
    Column {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 40
        spacing: 4

        Text {
            id: clockText
            color: "#F4F6F9"
            font.family: config.font || "Noto Sans"
            font.pixelSize: 44
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignRight
            text: Qt.formatTime(new Date(), "hh:mm AP")
        }
        Text {
            id: dateText
            color: "#A9B4C9"
            font.family: config.font || "Noto Sans"
            font.pixelSize: 16
            horizontalAlignment: Text.AlignRight
            text: Qt.formatDate(new Date(), "dddd, dd MMMM yyyy")
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            clockText.text = Qt.formatTime(new Date(), "hh:mm AP")
            dateText.text = Qt.formatDate(new Date(), "dddd, dd MMMM yyyy")
        }
    }

    // Center Login Card
    Rectangle {
        id: loginCard
        width: 420
        height: 440
        radius: 18
        anchors.centerIn: parent
        color: config.cardColor || "#D90B132B"
        border.color: config.cardBorder || "#33416B"
        border.width: 1.5

        // Top Tricolor accent stripe inside card
        Row {
            anchors.top: parent.top
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.topMargin: 16
            spacing: 6
            Rectangle { width: 64; height: 4; radius: 2; color: "#FF9933" }
            Rectangle { width: 64; height: 4; radius: 2; color: "#F4F6F9" }
            Rectangle { width: 64; height: 4; radius: 2; color: "#138808" }
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 32
            anchors.topMargin: 38
            spacing: 16

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: config.logo || "logo.png"
                sourceSize.width: 84
                sourceSize.height: 84
                fillMode: Image.PreserveAspectFit
            }

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "BHARAT OS"
                color: "#F4F6F9"
                font.family: config.font || "Noto Sans"
                font.pixelSize: 22
                font.weight: Font.Bold
                font.letterSpacing: 3
            }

            ComboBox {
                id: userSelector
                Layout.fillWidth: true
                Layout.preferredHeight: 42
                model: userModel
                currentIndex: userModel.lastIndex
                textRole: "name"
                font.pixelSize: 14
            }

            TextField {
                id: passwordField
                Layout.fillWidth: true
                Layout.preferredHeight: 44
                placeholderText: "Enter Password"
                echoMode: TextInput.Password
                focus: true
                color: "#F4F6F9"
                placeholderTextColor: "#A9B4C9"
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
                horizontalAlignment: Text.AlignHCenter
                color: "#FFB366"
                font.pixelSize: 12
                text: ""
            }

            Button {
                id: loginBtn
                Layout.fillWidth: true
                Layout.preferredHeight: 44
                text: "Sign In"
                onClicked: sddm.login(userSelector.currentText, passwordField.text, sessionSelector.currentIndex)
                contentItem: Text {
                    text: loginBtn.text
                    color: "#FFFFFF"
                    font.pixelSize: 15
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
                model: sessionModel
                currentIndex: sessionModel.lastIndex
                textRole: "name"
                font.pixelSize: 12
            }
        }
    }

    // Bottom Power Controls
    Row {
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 32
        spacing: 12

        Button {
            text: "Sleep"
            visible: sddm.canSuspend
            onClicked: sddm.suspend()
        }
        Button {
            text: "Restart"
            visible: sddm.canReboot
            onClicked: sddm.reboot()
        }
        Button {
            text: "Shut Down"
            visible: sddm.canPowerOff
            onClicked: sddm.powerOff()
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
