import http.server, json, mimetypes, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, io, zipfile, webbrowser, threading
from pathlib import Path

PORT = 8765
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data'
VERDIR = DATA / 'versions'
CUR = VERDIR / 'last.html'
IMGS = DATA / 'imgs-global'
STATE = DATA / 'state.json'
RULES = DATA / 'galiaf' / 'rules' / 'protocol.md'
PS_LOG = DATA / 'galiaf' / 'protocol_state.json'

def load_state():
    try:
        return json.loads(STATE.read_text(encoding='utf-8'))
    except Exception:
        return {'project': {'name': 'galiaf-project', 'orientation': 'portrait', 'mode': 'pages'}, 'versions': []}

def save_state(s):
    DATA.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding='utf-8')

def write_archive(text):
    s = load_state()
    ns = [v.get('n', 0) for v in s.get('versions', [])]
    n = (max(ns) + 1) if ns else 1
    d = VERDIR / ('ver-' + str(n))
    d.mkdir(parents=True, exist_ok=True)
    refs = set(re.findall(r'imgs-global/([^"\'\s)<>]+)', text))
    idir = d / ('imgs-' + str(n))
    for name in refs:
        src = IMGS / name
        if src.is_file():
            dst = idir / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    text = text.replace('imgs-global/', 'imgs-' + str(n) + '/')
    (d / ('ver-' + str(n) + '.html')).write_text(text, encoding='utf-8')
    s.setdefault('versions', []).append({'n': n, 'archived_at': time.strftime('%Y-%m-%d %H:%M:%S')})
    save_state(s)
    return n

def write_step(text):
    s = load_state()
    ks = [x.get('k', 0) for x in s.get('steps', [])]
    k = (max(ks) + 1) if ks else 1
    (VERDIR / ('step-' + str(k) + '.html')).write_text(text, encoding='utf-8')
    s.setdefault('steps', []).append({'k': k, 'ts': time.strftime('%Y-%m-%d %H:%M:%S')})
    save_state(s)
    return k

def load_ps():
    try:
        return json.loads(PS_LOG.read_text(encoding='utf-8'))
    except Exception:
        return {'runs': 0, 'err_streak': 0, 'corrections': 0}

def save_ps(p):
    try:
        PS_LOG.parent.mkdir(parents=True, exist_ok=True)
        PS_LOG.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError:
        pass

NET_RE = re.compile(r'\b(?:import|from)\s+(urllib(?:\.\w+)?|requests|http\.client|socket|ftplib|smtplib|aiohttp|telnetlib|xmlrpc)\b')
ABS_RE = re.compile(r'(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/')
GAL_RE = re.compile(r'(open|write_text|write_bytes|unlink|rmtree|remove)\s*\(\s*[\'\"][^\'\"]*galiaf', re.I)
CORE_LINE = ('[GALIAF-CORE] правила с якорями: data/galiaf/rules/protocol.md (READ-дамп от якоря). '
             'Ключевые: [GALIAF-R2] маркер первой строкой, один патч — одно сообщение; '
             '[GALIAF-R4] MUTATE=промежуточный шаг, MUTATE FINAL/COMMIT=полная версия; '
             '[GALIAF-R5] assert + одна запись write_text; [GALIAF-R6] контрольные суммы чисел; '
             '[GALIAF-R7] патчи офлайн; [GALIAF-R14] честность и проводник.')

def protocol_block(code, res, restored=None):
    ps = load_ps()
    ps['runs'] = ps.get('runs', 0) + 1
    viol = []
    if res.get('marker') == '?':
        viol.append('КОРРЕКЦИЯ [GALIAF-R2]: у патча нет маркера в первой строке. Первая строка-комментарий: GALIAF: MUTATE / MUTATE FINAL / READ / COMMIT.')
    code_s = code or ''
    if NET_RE.search(code_s) or re.search(r'\b(pip|easy_install|conda)\s+install\b', code_s):
        viol.append('КОРРЕКЦИЯ [GALIAF-R7]: в патче сетевой импорт или установка пакетов. Патчи только офлайн, стандартная библиотека.')
    if ABS_RE.search(code_s):
        viol.append('КОРРЕКЦИЯ [GALIAF-R3]: в патче абсолютный путь. Используйте переменные сервера: ROOT, DATA, CUR, IMGS, STATE, RULES.')
    if GAL_RE.search(code_s) and not restored:
        viol.append('КОРРЕКЦИЯ [GALIAF-R8]: патч пытается менять служебные файлы data/galiaf. Это запрещено; они защищены снапшотом и будут откатаны.')
    if restored:
        viol.append('КОРРЕКЦИЯ [GALIAF-R8]: патч пытался менять служебные файлы data/galiaf. Сервер откатил изменения: восстановлены ' + ', '.join(restored) + '. Служебные файлы защищены снапшотом.')
    if not res.get('ok'):
        ps['err_streak'] = ps.get('err_streak', 0) + 1
    else:
        ps['err_streak'] = 0
    ps['corrections'] = ps.get('corrections', 0) + len(viol)
    save_ps(ps)
    lines = [CORE_LINE]
    lines.extend(viol)
    if (ps['runs'] % 10 == 0) or ps['err_streak'] >= 2:
        lines.append('КАЛИБРОВКА [GALIAF-CORE]: пришлите READ-патч с дампом data/galiaf/rules/protocol.md (шаблон в разделе 3 инструкции) и восстановите протокол в контексте.')
    return '\n'.join(lines)

def run_patch(code):
    marker = None
    for line in code.splitlines():
        t = line.strip()
        if not t:
            continue
        if t.startswith('#'):
            if 'GALIAF: MUTATE FINAL' in t:
                marker = 'FINAL'
                break
            if 'GALIAF: MUTATE' in t:
                marker = 'MUTATE'
                break
            if 'GALIAF: COMMIT' in t:
                marker = 'COMMIT'
                break
            if 'GALIAF: READ' in t:
                marker = 'READ'
                break
            if t.startswith('#!') or (t.startswith('# -*-') and 'coding' in t):
                continue
            break
        break
    if marker is None:
        return {'ok': False, 'marker': '?', 'stdout': '', 'stderr': '',
                'error': 'В скрипте нет маркера GALIAF: MUTATE, GALIAF: MUTATE FINAL, GALIAF: COMMIT или GALIAF: READ в первой строке-комментарии.',
                'protocol': protocol_block(code, {'ok': False, 'marker': '?'})}
    if marker == 'COMMIT':
        if not CUR.is_file():
            return {'ok': False, 'marker': 'COMMIT', 'stdout': '', 'stderr': '',
                    'error': 'Фиксировать пока нечего: документ ещё не создан.',
                    'protocol': protocol_block(code, {'ok': False, 'marker': 'COMMIT'})}
        n = write_archive(CUR.read_text(encoding='utf-8', errors='replace'))
        return {'ok': True, 'marker': 'COMMIT', 'archived': n,
                'stdout': 'Текущая версия зафиксирована в архиве как Версия ' + str(n) + '.', 'stderr': '',
                'protocol': protocol_block(code, {'ok': True, 'marker': 'COMMIT'})}
    prelude = (
        'import pathlib, json, shutil, re, base64, io, os\n'
        'ROOT = pathlib.Path(' + repr(str(ROOT)) + ')\n'
        'DATA = ROOT / "data"\n'
        'VERDIR = DATA / "versions"\n'
        'CUR = VERDIR / "last.html"\n'
        'IMGS = DATA / "imgs-global"\n'
        'STATE = DATA / "state.json"\n'
        'RULES = DATA / "galiaf" / "rules" / "protocol.md"\n'
    )
    galdir = DATA / 'galiaf'
    snapshot = {}
    if galdir.is_dir():
        for f in galdir.rglob('*'):
            if f.is_file() and f.name != '_patch_run.py':
                try:
                    snapshot[f] = f.read_bytes()
                except OSError:
                    pass
    runfile = DATA / 'galiaf' / '_patch_run.py'
    runfile.parent.mkdir(parents=True, exist_ok=True)
    runfile.write_text(prelude + '\n' + code, encoding='utf-8')
    env = dict(os.environ)
    env['PYTHONIOENCODING'] = 'utf-8'
    try:
        p = subprocess.run([sys.executable, str(runfile)], cwd=str(ROOT), capture_output=True, timeout=120, env=env)
        out = p.stdout.decode('utf-8', errors='replace')
        err = p.stderr.decode('utf-8', errors='replace')
        ok = (p.returncode == 0)
    except subprocess.TimeoutExpired:
        out, err, ok = '', 'Превышен таймаут выполнения (120 секунд). Скрипт остановлен.', False
    restored = []
    if snapshot:
        if not galdir.is_dir():
            galdir.mkdir(parents=True, exist_ok=True)
        for f, b in snapshot.items():
            try:
                if not f.is_file() or f.read_bytes() != b:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(b)
                    restored.append(str(f.relative_to(DATA)))
            except OSError:
                pass
        if galdir.is_dir():
            for f in sorted(galdir.rglob('*')):
                if f.is_file() and f not in snapshot and f.name != '_patch_run.py':
                    try:
                        f.unlink()
                        restored.append(str(f.relative_to(DATA)) + ' (новый, удалён)')
                    except OSError:
                        pass
            for d in sorted(galdir.rglob('*'), reverse=True):
                if d.is_dir():
                    try:
                        d.rmdir()
                    except OSError:
                        pass
    archived = None
    step = None
    if ok and marker in ('MUTATE', 'FINAL') and CUR.is_file():
        newtext = CUR.read_text(encoding='utf-8', errors='replace')
        if marker == 'MUTATE':
            step = write_step(newtext)
        else:
            archived = write_archive(newtext)
    try:
        runfile.unlink()
    except OSError:
        pass
    res = {'ok': ok, 'marker': marker, 'stdout': out, 'stderr': err,
           'protocol': protocol_block(code, {'ok': ok, 'marker': marker}, restored)}
    if step:
        res['step'] = step
    if archived:
        res['archived'] = archived
    return res

def list_images():
    items = []
    if IMGS.is_dir():
        for f in sorted(IMGS.rglob('*')):
            if f.is_file():
                rel = str(f.relative_to(IMGS)).replace('\\', '/')
                items.append({'name': rel,
                              'url': '/files/imgs-global/' + urllib.parse.quote(rel),
                              'size': f.stat().st_size})
    return items

def find_browser():
    cands = [
        os.path.expandvars(r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe'),
        os.path.expandvars(r'%ProgramFiles%\Microsoft\Edge\Application\msedge.exe'),
        os.path.expandvars(r'%ProgramFiles%\Google\Chrome\Application\chrome.exe'),
        os.path.expandvars(r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe'),
        os.path.expandvars(r'%LocalAppData%\Google\Chrome\Application\chrome.exe'),
        shutil.which('msedge'), shutil.which('chrome'),
    ]
    for c in cands:
        if c and Path(c).is_file():
            return c
    return None

def export_pdf():
    if not CUR.is_file():
        return None, 'Текущая версия ещё не создана.'
    b = find_browser()
    if not b:
        return None, 'Не найден Edge или Chrome для печати в PDF. Установите любой из них и попробуйте снова.'
    tmpd = Path(tempfile.mkdtemp(prefix='galiaf_'))
    try:
        shutil.copy2(CUR, tmpd / 'doc.html')
        if IMGS.is_dir():
            shutil.copytree(IMGS, tmpd / 'imgs-global', dirs_exist_ok=True)
        out = tmpd / 'doc.pdf'
        base = [b, '--headless', '--disable-gpu', '--no-first-run']
        for extra in (['--no-pdf-header-footer'], ['--print-to-pdf-no-header']):
            cmd = base + extra + ['--print-to-pdf=' + str(out), Path(tmpd / 'doc.html').as_uri()]
            try:
                subprocess.run(cmd, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired:
                return None, 'Браузер не ответил за 120 секунд.'
            if out.is_file():
                return out.read_bytes(), None
        return None, 'Браузер не создал PDF. Проверьте, что документ открывается в браузере.'
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)

def export_html():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(CUR, 'document.html')
        if IMGS.is_dir():
            for f in IMGS.rglob('*'):
                if f.is_file():
                    z.write(f, 'imgs-global/' + str(f.relative_to(IMGS)).replace('\\', '/'))
    return buf.getvalue()

class H(http.server.BaseHTTPRequestHandler):
    server_version = 'Galiaf/1.0'

    def log_message(self, fmt, *args):
        pass

    def send_bytes(self, data, ctype, fname=None, status=200):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        if fname:
            try:
                fname.encode('ascii')
                self.send_header('Content-Disposition', 'attachment; filename="' + fname + '"')
            except UnicodeEncodeError:
                self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + urllib.parse.quote(fname))
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def send_json(self, obj, status=200):
        self.send_bytes(json.dumps(obj, ensure_ascii=False).encode('utf-8'),
                        'application/json; charset=utf-8', status=status)

    def serve_path(self, p):
        p = Path(p)
        try:
            inside = (str(p.resolve()).startswith(str(DATA.resolve()))
                      or str(p.resolve()).startswith(str(IMGS.resolve())))
        except Exception:
            inside = False
        if not inside or not p.is_file():
            return self.send_error(404)
        ctype = mimetypes.guess_type(str(p))[0] or 'application/octet-stream'
        if ctype.startswith('text/'):
            ctype += '; charset=utf-8'
        self.send_bytes(p.read_bytes(), ctype)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path).path
        if u in ('/', '/index.html'):
            return self.serve_path(Path(__file__).resolve().parent.parent / 'redactor' / 'index.html')
        if u == '/favicon.ico':
            return self.send_bytes(b'', 'image/x-icon')
        if u == '/api/state':
            s = load_state()
            s['has_current'] = CUR.is_file()
            s['root'] = str(ROOT)
            return self.send_json(s)
        if u == '/api/imgs':
            return self.send_json({'items': list_images()})
        if u == '/api/export/pdf':
            data, err = export_pdf()
            if err:
                return self.send_json({'error': err}, 500)
            return self.send_bytes(data, 'application/pdf', 'document.pdf')
        if u == '/api/export/html':
            if not CUR.is_file():
                return self.send_json({'error': 'Текущая версия ещё не создана.'}, 500)
            return self.send_bytes(export_html(), 'application/zip', 'galiaf-document-html.zip')
        if u.startswith('/files/'):
            rel = urllib.parse.unquote(u[len('/files/'):])
            if rel.startswith('imgs-global/'):
                p = IMGS / rel[len('imgs-global/'):]
            else:
                p = VERDIR / rel
            return self.serve_path(p)
        self.send_error(404)

    def do_POST(self):
        if self.path != '/api/run':
            return self.send_error(404)
        n = int(self.headers.get('Content-Length') or 0)
        if n > 5 * 1024 * 1024:
            return self.send_json({'ok': False, 'error': 'Скрипт слишком большой.'}, 500)
        body = self.rfile.read(n)
        try:
            code = json.loads(body.decode('utf-8'))['code']
        except Exception:
            return self.send_json({'ok': False, 'error': 'Некорректный запрос.'}, 500)
        return self.send_json(run_patch(code))

def already_running():
    try:
        import urllib.request
        with urllib.request.urlopen('http://127.0.0.1:' + str(PORT) + '/api/state', timeout=2) as r:
            json.loads(r.read().decode('utf-8'))
        return True
    except Exception:
        return False

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    VERDIR.mkdir(parents=True, exist_ok=True)
    IMGS.mkdir(parents=True, exist_ok=True)
    if already_running():
        print('[Galiaf] Сервер этого проекта уже запущен. Открываю редактор...')
        try:
            webbrowser.open('http://127.0.0.1:' + str(PORT))
        except Exception:
            pass
        return
    srv = None
    for port in range(PORT, PORT + 20):
        try:
            srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
            break
        except OSError:
            continue
    if srv is None:
        print('[Galiaf] Не удалось занять порт 8765-8784. Перезапустите start-project.bat позже.')
        return
    url = 'http://127.0.0.1:' + str(srv.server_address[1])
    print('[Galiaf] Редактор запущен: ' + url)
    print('[Galiaf] Не закрывайте это окно, пока работаете с проектом. Останов сервера: Ctrl+C.')
    try:
        threading.Timer(0.8, webbrowser.open, [url]).start()
    except Exception:
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
