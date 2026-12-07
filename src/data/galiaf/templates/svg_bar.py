# ШАБЛОН: столбчатая диаграмма SVG. READ-патчем прочитайте файл,
# подставьте свои данные и вставьте результат в документ.
data = [('Янв', 12.3), ('Фев', 18.1), ('Мар', 9.4)]   # подставь свои данные
W, H, PAD = 600, 300, 40
mx = max(v for _, v in data) or 1
bw = (W - 2 * PAD) / len(data)
parts = []
for k, (name, v) in enumerate(data):
    h = (H - 2 * PAD) * v / mx
    x = PAD + k * bw
    y = H - PAD - h
    parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#2f6df6"/>' % (x, y, bw * 0.7, h))
    parts.append('<text x="%.1f" y="%.1f" font-size="12" text-anchor="middle">%s: %g</text>' % (x + bw * 0.35, y - 6, name, v))
svg = '<svg viewBox="0 0 %d %d" width="100%%">%s</svg>' % (W, H, ''.join(parts))
# далее: anchor = '<!-- ДИАГРАММА -->'; assert anchor in t; CUR.write_text(t.replace(anchor, svg, 1))
print('OK: SVG собран; точек =', len(data), '; сумма =', round(sum(v for _, v in data), 1))
