/*
 *   Copyright 2016 David Edmundson <davidedmundson@kde.org>
 *
 *   This program is free software; you can redistribute it and/or modify
 *   it under the terms of the GNU Library General Public License as
 *   published by the Free Software Foundation; either version 2 or
 *   (at your option) any later version.
 *
 *   This program is distributed in the hope that it will be useful,
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *   GNU General Public License for more details
 *
 *   You should have received a copy of the GNU Library General Public
 *   License along with this program; if not, write to the
 *   Free Software Foundation, Inc.,
 *   51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.
 */
 
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support

ColumnLayout {
    spacing: 2

    property int clockSize: 100
    property string clockStyle: "font"  // "font" = original SF label, "stretched" = same font scaled taller, "tall" = drawn digits
    property int clockStretch: 96       // digit height, percent of clockSize (96 = original SF size)
    property int clockThickness: 17     // stroke width, percent of clockSize
    property real maxDigitHeight: 400
    property date now: new Date()
        FontLoader {
        id: fontbold
        source: "../fonts/SFUIText-Semibold.otf"
    }
    readonly property bool softwareRendering: GraphicsInfo.api === GraphicsInfo.Software
    Label {
        text: Qt.formatDateTime(now, "dddd, MMMM d")
        color: "white"
        opacity: 0.5
        style: softwareRendering ? Text.Outline : Text.Normal
        styleColor: softwareRendering ? ColorScope.backgroundColor : "transparent" //no outline, doesn't matter
        font.pointSize: Math.max(12, clockSize * 0.2)
        font.weight: Font.DemiBold
        font.capitalization: Font.Capitalize
        Layout.alignment: Qt.AlignHCenter
        font.family: fontbold.name

    }
    Label {
        visible: clockStyle === "font"
        text: Qt.formatDateTime(now, "hh:mm")
        color: "white"
        opacity: 0.5
        style: softwareRendering ? Text.Outline : Text.Normal
        styleColor: softwareRendering ? ColorScope.backgroundColor : "transparent"
        font.pointSize: clockSize
        font.bold: true
        Layout.alignment: Qt.AlignHCenter
        font.family: fontbold.name
    }
    // The real SF glyphs scaled vertically: clockStretch 96 = original height.
    // Horizontal strokes get thicker along with it, vertical ones do not.
    Item {
        id: stretchBox
        visible: clockStyle === "stretched"
        readonly property real yScale: Math.max(1, Math.min(
            clockStretch / 96, maxDigitHeight / Math.max(1, stretchedLabel.implicitHeight)))
        implicitWidth: stretchedLabel.implicitWidth
        implicitHeight: stretchedLabel.implicitHeight * yScale
        Layout.alignment: Qt.AlignHCenter
        Label {
            id: stretchedLabel
            text: Qt.formatDateTime(now, "hh:mm")
            color: "white"
            opacity: 0.5
            style: softwareRendering ? Text.Outline : Text.Normal
            styleColor: softwareRendering ? ColorScope.backgroundColor : "transparent"
            font.pointSize: clockSize
            font.bold: true
            font.family: fontbold.name
            transform: Scale { yScale: stretchBox.yScale }
        }
    }
    TallDigits {
        visible: clockStyle === "tall"
        time: Qt.formatDateTime(now, "HH:mm")
        digitWidth: clockSize * 0.72
        digitHeight: Math.max(digitWidth * 1.2,
                              Math.min(clockSize * clockStretch / 100, maxDigitHeight))
        thickness: clockSize * clockThickness / 100
        crossThickness: clockSize * 0.17   // horizontal strokes stop growing here
        opacity: 0.5
        Layout.alignment: Qt.AlignHCenter
        Layout.topMargin: thickness
    }
    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: now = new Date()
    }
    Plasma5Support.DataSource {
        id: timeSource
        engine: "time"
        connectedSources: ["Local"]
        interval: 1000
    }

}
