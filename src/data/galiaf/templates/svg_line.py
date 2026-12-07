# ШАБЛОН: линейный график SVG (принцип polyline).
data = [('Пн', 5), ('Вт', 8), ('Ср', 6), ('Чт', 9), ('Пт', 11)]
W, H, PAD = 600, 300, 40
mx = max(v for _, v in data) or 1
step = (W - 2 * PAD) / max(len(data) - 1, 1)
pts = []
for k, (name, v) in enumerate(data):
    x = PAD + k * step
    y = H - PAD - (H - 2 * PAD) * v / mx
    pts.append((x, y))
    parts_txt = ''
poly = ' '.join('%.1f,%.1f' % p for p in pts)
parts = ['<polyline points="%s" fill="none" stroke="#2f6df6" stroke-width="3"/>' % poly]
for (x, y), (name, v) in zip(pts, data):
    parts.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#2f6df6"/>' % (x, y))
    parts.append('<text x="%.1f" y="%.1f" font-size="12" text-anchor="middle">%s: %g</text>' % (x, y - 10, name, v))
svg = '<svg viewBox="0 0 %d %d" width="100%%">%s</svg>' % (W, H, ''.join(parts))
print('OK: линейный график; точек =', len(data))
