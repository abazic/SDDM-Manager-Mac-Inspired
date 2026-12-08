import QtQuick

// Digits drawn as strokes: the straight parts get longer with digitHeight,
// while stroke thickness and curve radius stay the same.
Row {
    id: digits

    property string time: "00:00"
    property real digitWidth: 70
    property real digitHeight: 240      // at least 2 * digitWidth
    property real thickness: 17
    property color color: "white"

    spacing: thickness
    LayoutMirroring.enabled: false      // never reverse the time on RTL locales
    LayoutMirroring.childrenInherit: true

    Repeater {
        model: digits.time.length

        Canvas {
            property string glyph: digits.time.charAt(index)

            width: glyph === ":" ? digits.thickness * 1.4 : digits.digitWidth
            height: digits.digitHeight
            onGlyphChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()

            Connections {
                target: digits
                function onThicknessChanged() { requestPaint() }
            }

            onPaint: {
                var c = getContext("2d"), w = width, h = height, t = digits.thickness
                var L = t/2, R = w - t/2, T = t/2, B = h - t/2
                var x = w/2, r = (R - L)/2, M = h/2, P = Math.PI

                c.reset()
                c.strokeStyle = digits.color
                c.fillStyle = digits.color
                c.lineWidth = t
                c.lineCap = "round"
                c.lineJoin = "round"

                if (glyph === ":") {
                    for (var i = 0; i < 2; i++) {
                        c.beginPath()
                        c.arc(x, h * (0.35 + i * 0.3), t * 0.6, 0, 2*P)
                        c.fill()
                    }
                    return
                }

                function capsule(a, b) {
                    c.moveTo(L, a + r)
                    c.arc(x, a + r, r, P, 2*P)
                    c.lineTo(R, b - r)
                    c.arc(x, b - r, r, 0, P)
                    c.closePath()
                }
                function six() {
                    c.moveTo(R, T + r)
                    c.arc(x, T + r, r, 0, P, true)
                    c.lineTo(L, B - r)
                    c.arc(x, B - r, r, P, 0, true)
                    c.lineTo(R, M + r)
                    c.arc(x, M + r, r, 0, P, true)
                }
                function lowerBowl() {
                    c.arc(x, M + r, r, 1.5*P, 2*P)
                    c.lineTo(R, B - r)
                    c.arc(x, B - r, r, 0, P)
                }

                c.beginPath()
                switch (glyph) {
                case "0": capsule(T, B); break
                case "1":
                    c.moveTo(x - r*0.7, T + r*0.7); c.lineTo(x + r*0.2, T); c.lineTo(x + r*0.2, B); break
                case "2":
                    c.moveTo(L, T + r)
                    c.arc(x, T + r, r, P, 2*P)
                    c.bezierCurveTo(R, M, L, M + (B - M)*0.3, L, B)
                    c.lineTo(R, B); break
                case "3":
                    c.moveTo(L, T + r)
                    c.arc(x, T + r, r, P, 2*P); c.lineTo(R, M - r)
                    c.arc(x, M - r, r, 0, P/2)
                    c.moveTo(x, M); lowerBowl(); break
                case "4":
                    c.moveTo(R - r*0.4, B); c.lineTo(R - r*0.4, T)
                    c.lineTo(L, h*0.68); c.lineTo(R, h*0.68); break
                case "5":
                    c.moveTo(R, T); c.lineTo(L, T); c.lineTo(L, M); c.lineTo(x, M)
                    lowerBowl(); break
                case "6": six(); break
                case "7":
                    c.moveTo(L, T); c.lineTo(R, T); c.lineTo(L + r*0.6, B); break
                case "8": capsule(T, M); capsule(M, B); break
                case "9":
                    c.translate(w, h); c.rotate(P); six(); break
                }
                c.stroke()
            }
        }
    }
}
