import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 1000
    height: 660
    visible: true
    title: "Bharat Language Center — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string actionMsg: ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                Text { text: "Bharat Language Center"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
                Text { text: "13 Supported Languages · Unicode Fonts · Fcitx5 Indian Keyboards (Ctrl+Space)"; color: BharatPalette.saffron; font.pixelSize: 12 }
            }
            Button { text: "Verify Fonts & Locales"; onClicked: languageBackend.checkFonts() }
            Button { text: "Fcitx5 Input Settings"; onClicked: languageBackend.openInputConfig() }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 16

            ListView {
                Layout.preferredWidth: 430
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
                            text: "Preview"
                            onClicked: languageBackend.previewLanguage(modelData.lang)
                        }
                        Button {
                            text: "Activate"
                            onClicked: actionMsg = languageBackend.setUserLanguage(modelData.locale, modelData.ime)
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Text { text: "Unicode & Translation Preview"; color: BharatPalette.ivory; font.pixelSize: 14; font.weight: Font.DemiBold }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 110
                    radius: 8
                    color: BharatPalette.deepIndigo
                    border.color: BharatPalette.saffron
                    TextArea {
                        anchors.fill: parent
                        anchors.margins: 8
                        readOnly: true
                        wrapMode: TextArea.Wrap
                        text: languageBackend.previewText
                        color: BharatPalette.ivory
                        background: Item {}
                    }
                }

                Text { text: "Live Keyboard Typing Test (Press Ctrl+Space to switch Indian keyboard)"; color: BharatPalette.ivory; font.pixelSize: 13; font.weight: Font.DemiBold }
                TextField {
                    Layout.fillWidth: true
                    placeholderText: "Type here in Telugu, Hindi, Tamil, Urdu, etc. to test Fcitx5..."
                }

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
