# ШАБЛОН: круговая диаграмма SVG (принцип polygon с центральной точкой).
data = [('А', 40), ('Б', 35), ('В', 25)]
W, H = 400, 400
cx = cy = R = 180
import math
total = sum(v for _, v in data) or 1
ang = -90.0
parts = []
for name, v in data:
    a2 = ang + 360.0 * v / total
    x1, y1 = cx + R * math.cos(math.radians(ang)), cy + R * math.sin(math.radians(ang))
    x2, y2 = cx + R * math.cos(math.radians(a2)), cy + R * math.sin(math.radians(a2))
    large = 1 if a2 - ang > 180 else 0
    parts.append('<path d="M%d,%d L%.1f,%.1f A%d,%d 0 %d 1 %.1f,%.1f Z" fill="hsl(%d,65%%,60%%)"/>' % (cx, cy, x1, y1, R, R, large, x2, y2, int(ang + 90)))
    lx, ly = cx + R * 0.65 * math.cos(math.radians((ang + a2) / 2)), cy + R * 0.65 * math.sin(math.radians((ang + a2) / 2))
    parts.append('<text x="%.1f" y="%.1f" font-size="13" text-anchor="middle">%s: %g%%</text>' % (lx, ly, name, round(100 * v / total, 1)))
    ang = a2
svg = '<svg viewBox="0 0 %d %d" width="100%%">%s</svg>' % (W, H, ''.join(parts))
print('OK: круговая диаграмма; долей =', len(data), '; сумма =', round(total, 1))
