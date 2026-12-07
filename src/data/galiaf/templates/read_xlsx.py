# ШАБЛОН: дамп Excel-файла (xlsx) без внешних библиотек.
import zipfile
import xml.etree.ElementTree as ET
XLSX = DATA / 'src' / 'book.xlsx'   # имя файла пользователя
MAX_ROWS = 300
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
z = zipfile.ZipFile(XLSX)
shared = []
if 'xl/sharedStrings.xml' in z.namelist():
    for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS + 'si'):
        shared.append(''.join(t.text or '' for t in si.iter(NS + 't')))
wb = ET.fromstring(z.read('xl/workbook.xml'))
names = [el.get('name') for el in wb.iter(NS + 'sheet')]
for idx, sname in enumerate(names, 1):
    try:
        sh = ET.fromstring(z.read('xl/worksheets/sheet%d.xml' % idx))
    except KeyError:
        continue
    print('=== Лист:', sname, '===')
    cnt = 0
    for row in sh.iter(NS + 'row'):
        cells = []
        for c in row.iter(NS + 'c'):
            v = c.find(NS + 'v')
            tt = c.get('t')
            if v is not None and v.text is not None:
                cells.append(shared[int(v.text)] if tt == 's' else v.text)
            else:
                isel = c.find(NS + 'is')
                cells.append(''.join(x.text or '' for x in isel.iter(NS + 't')) if isel is not None else '')
        print('\t'.join(cells))
        cnt += 1
        if cnt >= MAX_ROWS:
            print('... достигнут лимит %d строк' % MAX_ROWS)
            break
z.close()
