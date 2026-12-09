import QtQuick

// The real digit outlines from DigitShapes.qml. Only the straight vertical bands
// ("zones": hook tails, stems, diagonals) are lengthened as digitHeight grows;
// curves and stroke thickness stay exactly as designed.
Row {
    id: digits

    property string time: "00:00"
    property real digitWidth: 72
    property real digitHeight: 250
    property color color: "white"

    readonly property real unit: digitWidth / shapes.cell        // pixels per design unit
    readonly property real stroke: shapes.baseStroke * unit
    readonly property real minPixelHeight: shapes.minHeight * unit
    readonly property real effectiveHeight: Math.max(digitHeight, minPixelHeight)

    spacing: stroke
    LayoutMirroring.enabled: false      // never reverse the time on RTL locales
    LayoutMirroring.childrenInherit: true

    DigitShapes { id: shapes }

    Repeater {
        model: digits.time.length

        Canvas {
            property string glyph: digits.time.charAt(index)

            width: glyph === ":" ? digits.stroke * 1.4 : digits.digitWidth
            height: digits.effectiveHeight
            onGlyphChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            Component.onCompleted: requestPaint()

            Connections {
                target: digits
                function onColorChanged() { requestPaint() }
            }

            onPaint: {
                var c = getContext("2d"), h = height, u = digits.unit
                c.reset()
                c.fillStyle = digits.color

                if (glyph === ":") {
                    for (var i = 0; i < 2; i++) {
                        c.beginPath()
                        c.arc(width/2, h * (0.34 + i * 0.32), digits.stroke * 0.62, 0, 2*Math.PI)
                        c.fill()
                    }
                    return
                }

                var g = shapes.glyphs[glyph]
                if (!g) return
                var zones = g.zones, total = 0
                for (var z = 0; z < zones.length; z++) total += zones[z][1] - zones[z][0]
                // Stretch factor of the zones that makes the digit exactly h tall.
                var f = total > 0
                    ? Math.max(shapes.minZoneScale, (h/u - shapes.designHeight + total) / total)
                    : 1

                // Design y -> pixel y: linear outside the zones, f times steeper inside.
                function my(y) {
                    var extra = 0
                    for (var k = 0; k < zones.length; k++)
                        if (y > zones[k][0]) extra += Math.min(y, zones[k][1]) - zones[k][0]
                    return (y + (f - 1) * extra) * u
                }

                c.beginPath()
                for (var n = 0; n < g.contours.length; n++) {
                    var ops = g.contours[n].ops, p = g.contours[n].pts, q = 2
                    c.moveTo(p[0] * u, my(p[1]))
                    for (var o = 0; o < ops.length; o++) {
                        if (ops.charAt(o) === "L") {
                            c.lineTo(p[q] * u, my(p[q+1])); q += 2
                        } else {
                            c.bezierCurveTo(p[q] * u, my(p[q+1]), p[q+2] * u, my(p[q+3]),
                                            p[q+4] * u, my(p[q+5])); q += 6
                        }
                    }
                    c.closePath()
                }
                c.fill()
            }
        }
    }
}
