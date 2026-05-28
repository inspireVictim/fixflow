# FixFlow - запуск на Windows

Проект запускается как FastAPI-приложение. На Windows надежнее не активировать виртуальное окружение через `Activate.ps1`, а вызывать Python из `.venv` напрямую.

## Быстрый запуск

Откройте PowerShell и выполните команды по одной:

```powershell
cd C:\fixflow
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

После строки `Uvicorn running on http://127.0.0.1:8000` откройте в браузере:

```text
http://127.0.0.1:8000/
```

## Вход

| Логин | Пароль | Роль |
| --- | --- | --- |
| `admin` | `admin123` | Администратор |
| `manager` | `manager123` | Приемщик |
| `master` | `master123` | Мастер |
| `warehouse` | `warehouse123` | Кладовщик |

## Если `.venv` нет

Создайте окружение и установите зависимости:

```powershell
cd C:\fixflow
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Если команда `python` не находится, используйте `py`:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## Если PowerShell запрещает `Activate.ps1`

Активация не нужна. Используйте команды выше с прямым путем:

```powershell
.\.venv\Scripts\python.exe
```

Если все-таки хотите активировать окружение, можно разрешить скрипты только для текущего пользователя:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

## Если порт 8000 занят

Запустите на другом порту:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

И откройте:

```text
http://127.0.0.1:8001/
```

## Если вход падает с `500 Internal Server Error`

Переустановите зависимости. В проекте закреплен `bcrypt==4.0.1`, потому что `passlib 1.7.4` несовместим с `bcrypt 5.x`.

```powershell
cd C:\fixflow
.\.venv\Scripts\python.exe -m pip install --force-reinstall -r requirements.txt
```

Потом снова запустите сервер:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## Остановка

В окне PowerShell, где запущен сервер, нажмите:

```text
Ctrl+C
```

## Полезные адреса

- `http://127.0.0.1:8000/` - страница входа
- `http://127.0.0.1:8000/app` - основной интерфейс
- `http://127.0.0.1:8000/docs` - Swagger API
- `http://127.0.0.1:8000/redoc` - ReDoc API
