import QtQuick 2.15
import QtQuick.Controls 2.15 as QQC2
import QtQuick.Layouts 1.15
import SddmComponents 2.0

Rectangle {
    id: root
    width: 1280
    height: 800
    color: "#20232b"

    property string wallpaperPath: config.stringValue("wallpaper")
    property string loginPresentation: config.stringValue("loginPresentation")
    property string clockPosition: config.stringValue("clockPosition")
    property string currentTime: Qt.formatTime(new Date(), "h:mm")
    property string currentDate: Qt.formatDate(new Date(), "dddd, d MMMM")
    property string statusMessage: ""
    property bool loginBusy: false
    property string avatarSource: ""
    property string selectedUser: userModel.lastUser

    function updateAvatar() {
        if (userList.currentItem) {
            selectedUser = userList.currentItem.userName
            avatarSource = userList.currentItem.userIcon
        } else {
            avatarSource = ""
        }
    }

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
        cache: false
        visible: root.wallpaperPath.length > 0
    }

    Rectangle {
        anchors.fill: parent
        color: "#660b1019"
    }

    Component {
        id: clockContent
        Column {
            spacing: 4
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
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
                text: root.currentTime
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                color: "#e8eaf0"
                font.pixelSize: 18
                text: root.currentDate
            }
        }
    }

    Loader {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: 52
        sourceComponent: clockContent
        visible: config.boolValue("clockEnabled") && root.clockPosition === "top"
    }

    Loader {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 52
        sourceComponent: clockContent
        visible: config.boolValue("clockEnabled") && root.clockPosition === "bottom"
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 440)
        spacing: 18

        Loader {
            Layout.alignment: Qt.AlignHCenter
            sourceComponent: clockContent
            visible: config.boolValue("clockEnabled") && root.clockPosition === "center"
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

                Image {
                    Layout.alignment: Qt.AlignHCenter
                    source: root.avatarSource
                    visible: config.boolValue("showUserPictures")
                             && root.loginPresentation === "User list"
                             && root.avatarSource.length > 0
                    sourceSize.width: 88
                    sourceSize.height: 88
                    width: 88
                    height: 88
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    Rectangle {
                        anchors.fill: parent
                        radius: width / 2
                        color: "transparent"
                        border.color: "#88ffffff"
                        border.width: 2
                    }
                }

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

                ListView {
                    id: userList
                    Layout.fillWidth: true
                    Layout.preferredHeight: Math.min(contentHeight, 144)
                    visible: root.loginPresentation === "User list"
                    model: userModel
                    clip: true
                    spacing: 4
                    currentIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
                    delegate: QQC2.ItemDelegate {
                        property string userName: model.name
                        property string userIcon: model.icon
                        width: ListView.view.width
                        text: userName
                        highlighted: ListView.isCurrentItem
                        onClicked: {
                            userList.currentIndex = index
                            root.selectedUser = userName
                            root.avatarSource = userIcon
                            usernameField.text = userName
                        }
                    }
                    onCurrentIndexChanged: root.updateAvatar()
                    onCurrentItemChanged: root.updateAvatar()
                }

                QQC2.TextField {
                    id: usernameField
                    Layout.fillWidth: true
                    placeholderText: "Username"
                    text: root.selectedUser
                    visible: root.loginPresentation !== "User list"
                    enabled: !root.loginBusy
                    onAccepted: passwordField.forceActiveFocus()
                }

                QQC2.TextField {
                    id: passwordField
                    Layout.fillWidth: true
                    placeholderText: "Password"
                    echoMode: TextInput.Password
                    enabled: !root.loginBusy
                    onAccepted: root.attemptLogin()
                }

                QQC2.ComboBox {
                    id: sessionBox
                    width: parent.width
                    model: sessionModel
                    currentIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
                    enabled: !root.loginBusy
                }

                QQC2.Button {
                    Layout.fillWidth: true
                    text: root.loginBusy ? "Signing in…" : "Log In"
                    enabled: !root.loginBusy && sessionModel.count > 0
                    highlighted: true
                    onClicked: {
                        if (root.loginPresentation === "User list") {
                            usernameField.text = root.selectedUser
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

        QQC2.Button {
            text: "Sleep"
            visible: config.boolValue("showSleep") && sddm.canSuspend
            onClicked: sddm.suspend()
        }
        QQC2.Button {
            text: "Restart"
            visible: config.boolValue("showRestart") && sddm.canReboot
            onClicked: sddm.reboot()
        }
        QQC2.Button {
            text: "Shut Down"
            visible: config.boolValue("showShutdown") && sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            root.currentTime = Qt.formatTime(new Date(), "h:mm")
            root.currentDate = Qt.formatDate(new Date(), "dddd, d MMMM")
        }
    }

    Component.onCompleted: updateAvatar()
}
