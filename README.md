# Galiaf — релизы

Здесь лежат исходники локального инструмента Galiaf: сервер, редактор, протокол и шаблоны.

## Как выпустить новый релиз

1. Внесите правки в файлы в `src/`.
2. Запустите `python make_release.py v10` (версию можно поменять).
   Скрипт соберёт `release/galiaf-v10.zip` и напечатает SHA-256.
3. На GitHub: Releases → Draft a new release → тег `v10` →
   приложите файл `release/galiaf-v10.zip` → Publish.
4. Ссылка вида `https://github.com/ЛОГИН/РЕПО/releases/latest/download/galiaf-v10.zip`
   всегда указывает на свежий релиз.
5. Если хотите жёсткую проверку: впишите напечатанный SHA-256 в `GALIAF_SHA256`
   в начале init.bat (Приложение A промпта Galiaf).

## Состав src/

- `galiaf/server/server.py` — локальный сервер (патчи, версии, экспорт).
- `galiaf/redactor/index.html` — редактор.
- `galiaf/rules/protocol.md` — протокол с якорями (самоконтроль агента).
- `galiaf/templates/` — шаблоны: диаграммы SVG, дампы xlsx/docx.
- `start-project.bat` — запуск сервера и редактора.
- `data/state.json` — начальные настройки проекта.

Ничего из этого менять через патчи агента нельзя: сервер защищает служебные файлы
автоматическим откатом снапшота.
