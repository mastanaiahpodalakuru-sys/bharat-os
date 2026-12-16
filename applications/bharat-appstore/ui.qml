import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 920
    height: 600
    visible: true
    title: "Bharat App Store — BHARAT OS"
    color: BharatPalette.midnightNavy

    property string actionStatus: ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 16

        Text { text: "Bharat App Store"; color: BharatPalette.ivory; font.pixelSize: 24; font.weight: Font.Bold }
        Text { text: "Search, install, and remove signed Debian / BHARAT OS packages"; color: BharatPalette.mutedSilver; font.pixelSize: 12 }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            TextField {
                id: searchBox
                Layout.fillWidth: true
                placeholderText: "Search packages (e.g. vlc, gimp, python3, libreoffice)..."
                onAccepted: storeBackend.searchPackages(searchBox.text)
            }
            Button { text: "Search"; onClicked: storeBackend.searchPackages(searchBox.text) }
            Button { text: "Featured"; onClicked: { searchBox.text = ""; storeBackend.searchPackages("") } }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            TextField {
                id: pkgField
                Layout.fillWidth: true
                placeholderText: "Exact package name to install/remove (e.g. vlc)"
            }
            Button { text: "Install (Admin)"; onClicked: actionStatus = storeBackend.installPackage(pkgField.text) }
            Button { text: "Remove (Admin)"; onClicked: actionStatus = storeBackend.removePackage(pkgField.text) }
        }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            TextArea {
                readOnly: true
                font.family: "Noto Sans Mono"
                font.pixelSize: 12
                text: storeBackend.resultsText
                color: BharatPalette.ivory
                background: Rectangle { color: BharatPalette.deepIndigo; radius: 8 }
            }
        }

        Text { text: actionStatus; color: BharatPalette.indianGreenBright; font.pixelSize: 12 }
    }
}
