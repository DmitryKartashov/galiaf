# ШАБЛОН: дамп Word-файла (docx) без внешних библиотек.
import zipfile
import xml.etree.ElementTree as ET
DOCX = DATA / 'src' / 'doc.docx'   # имя файла пользователя
NSW = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
root = ET.fromstring(zipfile.ZipFile(DOCX).read('word/document.xml'))
for p in root.iter(NSW + 'p'):
    line = ''.join(t.text or '' for t in p.iter(NSW + 't'))
    if line.strip():
        print(line)
