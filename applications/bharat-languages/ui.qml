import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 960
    height: 620
    visible: true
    title: "Bharat Language Center — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string actionMsg: ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 16

        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                Text { text: "Bharat Language Center"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
                Text { text: "13 Supported Languages · Unicode Fonts · Fcitx5 Indian Keyboards"; color: BharatPalette.saffron; font.pixelSize: 12 }
            }
            Button { text: "Verify Fonts (fc-list)"; onClicked: languageBackend.checkFonts() }
            Button { text: "Configure Input Methods (Fcitx5)"; onClicked: languageBackend.openInputConfig() }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 16

            ListView {
                Layout.preferredWidth: 420
                Layout.fillHeight: true
                clip: true
                spacing: 8
                model: languageBackend.languages
                delegate: Rectangle {
                    width: ListView.view.width
                    height: 54
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: BharatPalette.borderNavy

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: modelData.name + " · " + modelData.native; color: BharatPalette.ivory; font.pixelSize: 14; font.weight: Font.DemiBold }
                            Text { text: modelData.locale + " (" + modelData.ime + ")"; color: BharatPalette.mutedSilver; font.pixelSize: 11 }
                        }
                        Button {
                            text: "Set Default"
                            onClicked: actionMsg = languageBackend.setUserLanguage(modelData.locale)
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                Text { text: "Font & Locale Verification Report"; color: BharatPalette.ivory; font.pixelSize: 14; font.weight: Font.DemiBold }
                ScrollView {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    TextArea {
                        readOnly: true
                        font.family: "Noto Sans Mono"
                        font.pixelSize: 11
                        text: languageBackend.fontReport + "\n\n---\n" + languageBackend.currentLocale
                        color: BharatPalette.ivory
                        background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
                    }
                }
            }
        }

        Text { text: actionMsg; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
    }
}
