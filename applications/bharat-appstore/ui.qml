import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

Window {
    width: 960
    height: 640
    visible: true
    title: "Bharat App Store — BHARAT OS"
    color: BharatPalette.midnightNavy

    Rectangle {
        anchors.fill: parent
        color: BharatPalette.midnightNavy

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            // Top Tricolor Bar
            Row {
                Layout.fillWidth: true
                Layout.preferredHeight: 4
                Rectangle { width: parent.width / 3; height: 4; color: BharatPalette.saffron }
                Rectangle { width: parent.width / 3; height: 4; color: BharatPalette.ivory }
                Rectangle { width: parent.width - (parent.width / 3) * 2; height: 4; color: BharatPalette.indianGreen }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 22
                spacing: 14

                // Header with Icon
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Image {
                        source: BharatAppIcon
                        Layout.preferredWidth: 40
                        Layout.preferredHeight: 40
                        fillMode: Image.PreserveAspectFit
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text { text: "Bharat App Store"; color: BharatPalette.ivory; font.pixelSize: 22; font.weight: Font.Bold }
                        Text { text: "Browse, search, install, and remove signed Debian & BHARAT OS applications"; color: BharatPalette.mutedSilver; font.pixelSize: 12 }
                    }
                }

                // Search Bar
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    TextField {
                        id: searchBox
                        Layout.fillWidth: true
                        placeholderText: "Search apps or packages (e.g. vlc, gimp, firefox, libreoffice)..."
                        color: BharatPalette.ivory
                        onAccepted: storeBackend.searchPackages(searchBox.text)
                    }
                    Button { text: "Search"; onClicked: storeBackend.searchPackages(searchBox.text) }
                    Button { text: "Featured"; onClicked: { searchBox.text = ""; storeBackend.searchPackages("") } }
                }

                // Manual Package Bar
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    TextField {
                        id: pkgField
                        Layout.fillWidth: true
                        placeholderText: "Click an app below or type exact package name (e.g. vlc)"
                        color: BharatPalette.ivory
                    }
                    Button {
                        text: "Install (Admin)"
                        enabled: !storeBackend.busy
                        onClicked: storeBackend.installPackage(pkgField.text)
                    }
                    Button {
                        text: "Remove (Admin)"
                        enabled: !storeBackend.busy
                        onClicked: storeBackend.removePackage(pkgField.text)
                    }
                }

                // Visual App Cards List with Icons
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 10
                    color: BharatPalette.midnightNavy
                    border.color: BharatPalette.borderNavy
                    clip: true

                    ListView {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 10
                        clip: true
                        model: storeBackend.catalogItems

                        delegate: Rectangle {
                            width: ListView.view.width
                            height: 76
                            radius: 10
                            color: BharatPalette.deepIndigo
                            border.color: cardMouse.containsMouse ? BharatPalette.saffron : BharatPalette.borderNavy

                            MouseArea {
                                id: cardMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: pkgField.text = modelData.pkg
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 14

                                Image {
                                    source: modelData.iconUrl
                                    Layout.preferredWidth: 46
                                    Layout.preferredHeight: 46
                                    fillMode: Image.PreserveAspectFit
                                    smooth: true
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 3
                                    RowLayout {
                                        spacing: 8
                                        Text { text: modelData.title; color: BharatPalette.ivory; font.pixelSize: 15; font.weight: Font.Bold }
                                        Rectangle {
                                            radius: 4
                                            color: BharatPalette.slateNavy
                                            implicitWidth: catLbl.implicitWidth + 12
                                            implicitHeight: 20
                                            Text { id: catLbl; anchors.centerIn: parent; text: modelData.category; color: BharatPalette.saffron; font.pixelSize: 11 }
                                        }
                                        Rectangle {
                                            radius: 4
                                            color: modelData.installed ? BharatPalette.indianGreen : BharatPalette.slateNavy
                                            implicitWidth: stLbl.implicitWidth + 12
                                            implicitHeight: 20
                                            Text { id: stLbl; anchors.centerIn: parent; text: modelData.installed ? "Installed" : "Available"; color: BharatPalette.ivory; font.pixelSize: 11 }
                                        }
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: modelData.pkg + " — " + modelData.summary
                                        color: BharatPalette.mutedSilver
                                        font.pixelSize: 12
                                        elide: Text.ElideRight
                                    }
                                }

                                Button {
                                    text: modelData.builtin ? "Built-in" : (modelData.installed ? "Remove" : "Install")
                                    enabled: !storeBackend.busy && !modelData.builtin
                                    onClicked: {
                                        pkgField.text = modelData.pkg
                                        if (modelData.installed) {
                                            storeBackend.removePackage(modelData.pkg)
                                        } else {
                                            storeBackend.installPackage(modelData.pkg)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: storeBackend.statusText
                    color: BharatPalette.indianGreenBright
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }
            }
        }
    }
}
