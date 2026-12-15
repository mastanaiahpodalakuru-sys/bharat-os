import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import calamares.slideshow 1.0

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
            note: "BHARAT OS is being installed — built with simplicity and dignity for every citizen.",
            portrait: "slides/01-gandhi.jpg",
            initials: "MG"
        },
        {
            title: "Dr. B. R. Ambedkar",
            subtitle: "1891 – 1956 · Chief Architect of the Indian Constitution",
            quote: "Cultivation of mind should be the ultimate aim of human existence.",
            note: "Empowering education, accessibility, and equal opportunity across 13 Indian languages.",
            portrait: "slides/02-ambedkar.jpg",
            initials: "BA"
        },
        {
            title: "Sardar Vallabhbhai Patel",
            subtitle: "1875 – 1950 · Unifier of Modern India",
            quote: "Every citizen of India must remember that he is an Indian and has every right in this country.",
            note: "Setting up core system services, security defaults, and regional support.",
            portrait: "slides/03-patel.jpg",
            initials: "SP"
        },
        {
            title: "Netaji Subhas Chandra Bose",
            subtitle: "1897 – 1945 · Symbol of Courage & Self-Reliance",
            quote: "Never lose faith in the destiny of India.",
            note: "Configuring a resilient, independent desktop OS engineered in India.",
            portrait: "slides/04-bose.jpg",
            initials: "SB"
        },
        {
            title: "Shaheed Bhagat Singh",
            subtitle: "1907 – 1931 · Fearless Spirit of Youth",
            quote: "They may kill me, but they cannot kill my ideas.",
            note: "Installing native KDE Plasma desktop and Bharat OS applications.",
            portrait: "slides/05-bhagat-singh.jpg",
            initials: "BS"
        },
        {
            title: "Rani Lakshmibai of Jhansi",
            subtitle: "1828 – 1858 · Icon of Valor & Determination",
            quote: "We fight for independence and self-respect.",
            note: "Applying Bharat OS Midnight Navy, Saffron, and Indian Green visual identity.",
            portrait: "slides/06-lakshmibai.jpg",
            initials: "RL"
        },
        {
            title: "Dr. A. P. J. Abdul Kalam",
            subtitle: "1931 – 2015 · Missile Man of India & People's President",
            quote: "Dream, dream, dream. Dreams transform into thoughts and thoughts result in action.",
            note: "Finalizing bootloader and system configuration. Almost ready!",
            portrait: "slides/07-kalam.jpg",
            initials: "AK"
        }
    ]

    Timer {
        id: slideTimer
        interval: 6500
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

        // Smooth sliding horizontal strip of leader cards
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

                    // Portrait Frame
                    Rectangle {
                        Layout.preferredWidth: 230
                        Layout.preferredHeight: 280
                        Layout.alignment: Qt.AlignVCenter
                        radius: 14
                        color: "#1C2541"
                        border.color: "#FF9933"
                        border.width: 2
                        clip: true

                        Image {
                            id: portraitImg
                            anchors.fill: parent
                            anchors.margins: 3
                            source: modelData.portrait
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                        }

                        // Fallback monogram when portrait image file is not yet staged
                        Column {
                            anchors.centerIn: parent
                            spacing: 8
                            visible: portraitImg.status !== Image.Ready

                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: modelData.initials
                                color: "#FF9933"
                                font.pixelSize: 44
                                font.weight: Font.Bold
                            }
                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: "Portrait Pending"
                                color: "#A9B4C9"
                                font.pixelSize: 12
                            }
                        }
                    }

                    // Leader Tribute & Install Context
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

        // Slide indicator dots
        Row {
            id: indicatorRow
            anchors.bottom: parent.bottom
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottomMargin: 16
            spacing: 10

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
    }
}
