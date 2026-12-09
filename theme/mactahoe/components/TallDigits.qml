import QtQuick

// Digits drawn as strokes. digitHeight lengthens the straight parts and the
// hooks. thickness widens only the vertical strokes: horizontal strokes stay
// at crossThickness (or thickness, when that is smaller).
Row {
    id: digits

    property string time: "00:00"
    property real digitWidth: 72
    property real digitHeight: 96       // original SF digit height at clock size 100
    property real thickness: 17         // width of vertical strokes
    property real crossThickness: 17    // height of horizontal strokes (upper limit)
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
                function onCrossThicknessChanged() { requestPaint() }
            }

            onPaint: {
                var c = getContext("2d"), h = height
                // Everything is drawn in a space squeezed horizontally by sx, then
                // scaled back: vertical strokes come out thickness wide, horizontal
                // ones t (= tb) high.
                var tb = Math.min(digits.crossThickness, digits.thickness)
                var sx = digits.thickness / tb
                var t = tb, w = width / sx
                var L = t/2, R = w - t/2, T = t/2, B = h - t/2
                var x = w/2, r = (R - L)/2, M = h*0.49
                // Curve height stays fixed; the extra height goes into the
                // straight vertical tail (hk) of each hook.
                var v = Math.min(r * 1.3, (M - T) * 0.47)
                var hk = Math.max(0, Math.min(h * 0.17, (M - T) - 2*v - t*1.2))
                var k = 0.62        // above 0.55 gives SF's squarer shoulders

                c.reset()
                c.strokeStyle = digits.color
                c.fillStyle = digits.color
                c.lineWidth = t
                c.lineCap = "butt"
                c.lineJoin = "miter"
                c.miterLimit = 3

                if (glyph === ":") {
                    var dot = (digits.thickness + tb) / 2 * 0.62
                    for (var i = 0; i < 2; i++) {
                        c.beginPath()
                        c.arc(width/2, h * (0.34 + i * 0.32), dot, 0, 2*Math.PI)
                        c.fill()
                    }
                    return
                }
                c.scale(sx, 1)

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
                    move(R, T + v*0.9 + hk); line(R, T + v*0.9)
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
                    // flag (grows with the height), then a stem to the bottom edge
                    move(stem - r*1.15, T + Math.max(r*0.85, h*0.15)); line(stem, T); line(stem, h)
                    break
                }
                case "2":
                    move(L, T + v*1.05 + hk); line(L, T + v*1.05)
                    curve(x, T, false); curve(R, T + v, true)
                    var ex = x + r*0.1, ey = M + (B - M)*0.3, fx = L + t*0.15
                    // second control point lies on the straight leg: no kink
                    c.bezierCurveTo(R, T + v*1.9, ex - (fx - ex)*0.3, ey - (B - ey)*0.3, ex, ey)
                    line(fx, B)
                    line(w, B)
                    break
                case "3":
                    move(L + t*0.05, T + v*0.85 + hk); line(L + t*0.05, T + v*0.85)
                    curve(x, T, false); curve(R - r*0.08, T + v, true)
                    line(R - r*0.08, M - v)
                    curve(x - r*0.1, M, false)
                    move(x - r*0.45, M); line(x, M)
                    curve(R, M + v, true)
                    line(R, B - v)
                    curve(x, B, false)
                    curve(L, B - v*0.85, true)
                    line(L, B - v*0.85 - hk)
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
                    line(L, B - v*0.85 - hk)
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
