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
                var x = w/2, r = (R - L)/2, M = h*0.49
                // Curve height: slightly taller than a circle, never overlapping.
                var v = Math.min(r * 1.25, (M - T) / 2)
                var k = 0.62        // above 0.55 gives SF's squarer shoulders

                c.reset()
                c.strokeStyle = digits.color
                c.fillStyle = digits.color
                c.lineWidth = t
                c.lineCap = "butt"
                c.lineJoin = "miter"
                c.miterLimit = 3

                if (glyph === ":") {
                    for (var i = 0; i < 2; i++) {
                        c.beginPath()
                        c.arc(x, h * (0.34 + i * 0.32), t * 0.62, 0, 2*Math.PI)
                        c.fill()
                    }
                    return
                }

                // Quarter curve from the current point to (ex, ey),
                // leaving it horizontally (flat = true) or vertically.
                var px = 0, py = 0
                function move(ax, ay) { c.moveTo(ax, ay); px = ax; py = ay }
                function line(ax, ay) { c.lineTo(ax, ay); px = ax; py = ay }
                function curve(ex, ey, flat) {
                    if (flat)
                        c.bezierCurveTo(px + (ex - px)*k, py, ex, ey - (ey - py)*k, ex, ey)
                    else
                        c.bezierCurveTo(px, py + (ey - py)*k, ex - (ex - px)*k, ey, ex, ey)
                    px = ex; py = ey
                }
                // Closed bowl between top a and bottom b, half-width q.
                function bowl(a, b, q, cv) {
                    move(x - q, a + cv)
                    curve(x, a, false); curve(x + q, a + cv, true)
                    line(x + q, b - cv)
                    curve(x, b, false); curve(x - q, b - cv, true)
                    c.closePath()
                }
                function six() {
                    move(R, T + v*0.9)
                    curve(x, T, false); curve(L, T + v, true)
                    line(L, B - v)
                    curve(x, B, false); curve(R, B - v, true)
                    line(R, M + v)
                    curve(x, M, false); curve(L, M + v, true)
                }

                c.beginPath()
                switch (glyph) {
                case "0": bowl(T, B, r, Math.min(r * 1.45, (B - T) / 2)); break
                case "1": {
                    var stem = x + r*0.3
                    // flag, then a stem running to the bottom edge
                    move(stem - r*1.15, T + r*0.85); line(stem, T); line(stem, h)
                    break
                }
                case "2":
                    move(L, T + v*1.05)
                    curve(x, T, false); curve(R, T + v, true)
                    var ex = x + r*0.1, ey = M + (B - M)*0.3, fx = L + t*0.15
                    // second control point lies on the straight leg: no kink
                    c.bezierCurveTo(R, T + v*1.9, ex - (fx - ex)*0.3, ey - (B - ey)*0.3, ex, ey)
                    line(fx, B)
                    line(w, B)
                    break
                case "3":
                    move(L + t*0.05, T + v*0.85)
                    curve(x, T, false); curve(R - r*0.08, T + v, true)
                    line(R - r*0.08, M - v)
                    curve(x - r*0.1, M, false)
                    move(x - r*0.45, M); line(x, M)
                    curve(R, M + v, true)
                    line(R, B - v)
                    curve(x, B, false)
                    curve(L, B - v*0.85, true)
                    break
                case "4": {
                    var s4 = R - r*0.45, bar = h*0.7
                    // stem and diagonal are cut flat by the top edge, like SF
                    move(s4, h); line(s4, 0)
                    move(s4, 0); line(L, bar - t*0.3); line(L, bar); line(w, bar)
                    break
                }
                case "5":
                    move(w - t*0.1, T); line(L + r*0.18, T)
                    line(L + r*0.04, M + v*0.25)
                    c.bezierCurveTo(L + r*0.35, M - v*0.1, x - r*0.3, M - v*0.1, x, M - v*0.1)
                    px = x; py = M - v*0.1
                    curve(R, M + v, true)
                    line(R, B - v)
                    curve(x, B, false)
                    curve(L, B - v*0.85, true)
                    break
                case "6": six(); break
                case "7":
                    // straight leg, clipped flat by the bottom edge
                    move(0, T); line(R, T)
                    line(x - r*0.45, h)
                    break
                case "8":
                    bowl(T, M, r*0.88, v)
                    bowl(M, B, r, v)
                    break
                case "9":
                    c.translate(w, h); c.rotate(Math.PI)
                    M = h - M       // keep the waist of 9 where 6 mirrors it
                    six(); break
                }
                c.stroke()
            }
        }
    }
}
