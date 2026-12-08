import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1280
    height: 800
    color: "#20232b"

    property string wallpaperPath: config.stringValue("wallpaper")
    property string loginPresentation: config.stringValue("loginPresentation")
    property string selectedUser: userModel.lastUser
    property string statusMessage: ""
    property bool loginBusy: false

    function attemptLogin() {
        if (usernameField.text.trim().length === 0) {
            statusMessage = "Enter a username."
            usernameField.forceActiveFocus()
            return
        }
        loginBusy = true
        statusMessage = "Signing in…"
        sddm.login(usernameField.text, passwordField.text, sessionBox.currentIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.loginBusy = false
            root.statusMessage = "Login failed. Check your username and password."
            passwordField.text = ""
            passwordField.forceActiveFocus()
        }
        function onLoginSucceeded() {
            root.loginBusy = false
        }
        function onInformationMessage(message) {
            root.statusMessage = message
        }
    }

    Image {
        anchors.fill: parent
        source: root.wallpaperPath
        fillMode: {
            const mode = config.stringValue("wallpaperMode")
            if (mode === "Fit") return Image.PreserveAspectFit
            if (mode === "Center") return Image.Pad
            return Image.PreserveAspectCrop
        }
        asynchronous: true
        visible: root.wallpaperPath.length > 0
    }

    Rectangle {
        anchors.fill: parent
        color: "#660b1019"
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 440)
        spacing: 18

        ColumnLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: 4
            visible: config.boolValue("clockEnabled")
                     && config.stringValue("clockPosition") === "center"

            Text {
                id: clockText
                Layout.alignment: Qt.AlignHCenter
                color: "white"
                font.family: config.stringValue("clockFont")
                font.pixelSize: config.intValue("clockSize")
                font.weight: {
                    const weight = config.stringValue("clockWeight")
                    if (weight === "bold") return Font.Bold
                    if (weight === "medium") return Font.Medium
                    if (weight === "normal") return Font.Normal
                    return Font.Light
                }
                text: Qt.formatTime(new Date(), "h:mm")
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                color: "#e8eaf0"
                font.pixelSize: 18
                text: Qt.formatDate(new Date(), "dddd, d MMMM")
            }
        }

        Rectangle {
            Layout.fillWidth: true
            radius: 24
            color: "#d91c2430"
            border.color: "#55ffffff"
            border.width: 1
            implicitHeight: loginColumn.implicitHeight + 48

            ColumnLayout {
                id: loginColumn
                anchors.fill: parent
                anchors.margins: 24
                spacing: 14

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: "Welcome"
                    color: "white"
                    font.pixelSize: 25
                    font.weight: Font.DemiBold
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    visible: config.boolValue("messageEnabled")
                             && config.stringValue("message").length > 0
                    text: config.stringValue("message")
                    color: "#e8eaf0"
                    wrapMode: Text.Wrap
                    horizontalAlignment: Text.AlignHCenter
                    Layout.fillWidth: true
                }

                ComboBox {
                    id: userBox
                    Layout.fillWidth: true
                    visible: root.loginPresentation === "User list"
                    model: userModel
                    textRole: "name"
                    currentIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
                    onActivated: {
                        if (currentIndex >= 0)
                            usernameField.text = userModel.get(currentIndex).name
                    }
                }

                TextField {
                    id: usernameField
                    Layout.fillWidth: true
                    placeholderText: "Username"
                    text: root.loginPresentation === "User list"
                          && userModel.lastIndex >= 0 ? userModel.lastUser : ""
                    visible: root.loginPresentation !== "User list"
                    enabled: !root.loginBusy
                    onAccepted: passwordField.forceActiveFocus()
                }

                TextField {
                    id: passwordField
                    Layout.fillWidth: true
                    placeholderText: "Password"
                    echoMode: TextInput.Password
                    enabled: !root.loginBusy
                    onAccepted: root.attemptLogin()
                }

                ComboBox {
                    id: sessionBox
                    Layout.fillWidth: true
                    model: sessionModel
                    textRole: "name"
                    currentIndex: sessionModel.lastIndex
                    enabled: !root.loginBusy
                }

                Button {
                    Layout.fillWidth: true
                    text: root.loginBusy ? "Signing in…" : "Log In"
                    enabled: !root.loginBusy && sessionModel.count > 0
                    highlighted: true
                    onClicked: {
                        if (root.loginPresentation === "User list"
                                && userBox.currentIndex >= 0) {
                            usernameField.text = userModel.get(userBox.currentIndex).name
                        }
                        root.attemptLogin()
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: root.statusMessage.length > 0
                    text: root.statusMessage
                    color: "#ffd2d2"
                    wrapMode: Text.Wrap
                    horizontalAlignment: Text.AlignHCenter
                }
            }
        }
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        spacing: 10

        Button {
            text: "Sleep"
            visible: config.boolValue("showSleep") && sddm.canSuspend
            onClicked: sddm.suspend()
        }
        Button {
            text: "Restart"
            visible: config.boolValue("showRestart") && sddm.canReboot
            onClicked: sddm.reboot()
        }
        Button {
            text: "Shut Down"
            visible: config.boolValue("showShutdown") && sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: clockText.text = Qt.formatTime(new Date(), "h:mm")
    }
}
