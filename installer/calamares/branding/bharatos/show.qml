import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import calamares.slideshow

Presentation {
    id: presentation

    function onActivate() {
        slideTimer.restart()
    }

    function onLeave() {
        slideTimer.stop()
    }

    property int currentSlide: 0

    readonly property var leaders: [
        {
            title: "Mahatma Gandhi",
            subtitle: "1869 – 1948 · Father of the Nation",
            quote: "Be the change that you wish to see in the world.",
            note: "Installing BHARAT OS — designed with simplicity and dignity for everyone.",
            portrait: "slides/01-gandhi.svg"
        },
        {
            title: "Dr. B. R. Ambedkar",
            subtitle: "1891 – 1956 · Chief Architect of the Indian Constitution",
            quote: "Cultivation of mind should be the ultimate aim of human existence.",
            note: "Empowering education, accessibility, and 13 Indian languages across BHARAT OS.",
            portrait: "slides/02-ambedkar.svg"
        },
        {
            title: "Sardar Vallabhbhai Patel",
            subtitle: "1875 – 1950 · Unifier of Modern India",
            quote: "Every citizen of India must remember that he is an Indian and has every right in this country.",
            note: "Configuring core systemd services, AppArmor security, and regional support.",
            portrait: "slides/03-patel.svg"
        },
        {
            title: "Netaji Subhas Chandra Bose",
            subtitle: "1897 – 1945 · Symbol of Courage & Self-Reliance",
            quote: "Never lose faith in the destiny of India.",
            note: "Building an independent, resilient desktop operating system engineered in India.",
            portrait: "slides/04-bose.svg"
        },
        {
            title: "Shaheed Bhagat Singh",
            subtitle: "1907 – 1931 · Fearless Spirit of Youth",
            quote: "They may kill me, but they cannot kill my ideas.",
            note: "Installing KDE Plasma 6 desktop and native Bharat OS applications.",
            portrait: "slides/05-bhagat-singh.svg"
        },
        {
            title: "Rani Lakshmibai of Jhansi",
            subtitle: "1828 – 1858 · Icon of Valor & Determination",
            quote: "We fight for independence and self-respect.",
            note: "Applying BHARAT OS Midnight Navy, Saffron, and Indian Green visual identity.",
            portrait: "slides/06-lakshmibai.svg"
        },
        {
            title: "Dr. A. P. J. Abdul Kalam",
            subtitle: "1931 – 2015 · Scientist & People's President",
            quote: "Dream, dream, dream. Dreams transform into thoughts and thoughts result in action.",
            note: "Finalizing BharatOS bootloader and system configuration. Almost ready!",
            portrait: "slides/07-kalam.svg"
        }
    ]

    Timer {
        id: slideTimer
        interval: 6000
        running: true
        repeat: true
        onTriggered: {
            presentation.currentSlide = (presentation.currentSlide + 1) % presentation.leaders.length
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#0B132B"

        // Top tricolor accent bar
        Row {
            id: topRibbon
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: 5
            Rectangle { width: parent.width / 3; height: 5; color: "#FF9933" }
            Rectangle { width: parent.width / 3; height: 5; color: "#F4F6F9" }
            Rectangle { width: parent.width - (parent.width / 3) * 2; height: 5; color: "#138808" }
        }

        // Horizontal scrolling carousel
        ListView {
            id: carousel
            anchors.top: topRibbon.bottom
            anchors.bottom: indicatorRow.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: 24
            orientation: ListView.Horizontal
            interactive: false
            clip: true
            model: presentation.leaders
            currentIndex: presentation.currentSlide
            highlightRangeMode: ListView.StrictlyEnforceRange
            highlightMoveDuration: 550

            delegate: Item {
                width: carousel.width
                height: carousel.height

                RowLayout {
                    anchors.fill: parent
                    spacing: 28

                    Image {
                        Layout.preferredWidth: 230
                        Layout.preferredHeight: 270
                        Layout.alignment: Qt.AlignVCenter
                        source: modelData.portrait
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignVCenter
                        spacing: 12

                        Text {
                            text: "HONOURING INDIA'S LEGACY"
                            color: "#FF9933"
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.letterSpacing: 2
                        }

                        Text {
                            Layout.fillWidth: true
                            text: modelData.title
                            color: "#F4F6F9"
                            font.pixelSize: 28
                            font.weight: Font.Bold
                            wrapMode: Text.WordWrap
                        }

                        Text {
                            Layout.fillWidth: true
                            text: modelData.subtitle
                            color: "#1EA83C"
                            font.pixelSize: 14
                            font.weight: Font.DemiBold
                            wrapMode: Text.WordWrap
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            height: 1
                            color: "#33416B"
                        }

                        Text {
                            Layout.fillWidth: true
                            text: "\"" + modelData.quote + "\""
                            color: "#F4F6F9"
                            font.pixelSize: 16
                            font.italic: true
                            wrapMode: Text.WordWrap
                        }

                        Text {
                            Layout.fillWidth: true
                            text: modelData.note
                            color: "#A9B4C9"
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }

        // Prev / Dots / Next controls
        Row {
            id: indicatorRow
            anchors.bottom: parent.bottom
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottomMargin: 14
            spacing: 12

            Button {
                text: "<"
                onClicked: {
                    presentation.currentSlide = (presentation.currentSlide - 1 + presentation.leaders.length) % presentation.leaders.length
                    slideTimer.restart()
                }
            }

            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8
                Repeater {
                    model: presentation.leaders.length
                    Rectangle {
                        width: index === presentation.currentSlide ? 24 : 8
                        height: 8
                        radius: 4
                        color: index === presentation.currentSlide ? "#FF9933" : "#33416B"
                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                presentation.currentSlide = index
                                slideTimer.restart()
                            }
                        }
                    }
                }
            }

            Button {
                text: ">"
                onClicked: {
                    presentation.currentSlide = (presentation.currentSlide + 1) % presentation.leaders.length
                    slideTimer.restart()
                }
            }
        }
    }
}
