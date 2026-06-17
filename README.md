# Transcriber

Веб-сервис на FastAPI для загрузки аудиофайлов, транскрибации через OpenAI `gpt-4o-transcribe` и скачивания результата в формате `.txt`.

## Что умеет сервис

- загружает `mp3`, `mp4`, `mpeg`, `mpga`, `m4a`, `wav`, `webm`;
- использует только старшую модель `gpt-4o-transcribe`;
- автоматически режет длинные аудиофайлы на чанки по 20 минут;
- последовательно отправляет чанки в OpenAI;
- поддерживает прокси для запросов к OpenAI;
- отдает готовый `.txt` без перезагрузки страницы.

## Запуск только через Docker Desktop

1. Убедитесь, что Docker Desktop запущен.
2. Заполните `.env` на основе `.env.example`.
3. Укажите реальный `OPENAI_API_KEY`.
4. Выполните:

```bash
docker compose up --build
```

После запуска приложение будет доступно по адресу [http://localhost:8000](http://localhost:8000).

## Проверка тестов

```bash
docker compose run --rm app pytest
```

## Переменные окружения

- `OPENAI_API_KEY` — ключ API OpenAI.
- `OPENAI_PROXY_URL` — URL прокси для запросов к OpenAI.
- `OPENAI_PROXY_USERNAME` — логин прокси, если требуется.
- `OPENAI_PROXY_PASSWORD` — пароль прокси, если требуется.
- `MAX_FILE_SIZE_MB` — максимальный размер файла в мегабайтах.
- `UPLOAD_DIR` — каталог хранения исходных файлов.
- `RESULT_DIR` — каталог хранения результатов.
- `WHISPER_MODEL` — модель транскрибации, используется `gpt-4o-transcribe`.
- `FILE_TTL_HOURS` — срок хранения временных файлов.
- `TRANSCRIPTION_CHUNK_MINUTES` — длина одного чанка длинного аудио.

## Развертывание на удаленном сервере

### 1. Подготовка сервера

Нужен Linux-сервер с публичным IP. Установите:

- `Docker Engine`
- `Docker Compose Plugin`
- `git`

Проверьте:

```bash
docker --version
docker compose version
git --version
```

### 2. Клонирование проекта

```bash
git clone https://github.com/kodjooo/transcriber.git
cd transcriber
```

### 3. Подготовка `.env`

```bash
cp .env.example .env
```

Минимальный пример:

```env
OPENAI_API_KEY=ваш_реальный_ключ_openai
OPENAI_PROXY_URL=
OPENAI_PROXY_USERNAME=
OPENAI_PROXY_PASSWORD=
MAX_FILE_SIZE_MB=25
UPLOAD_DIR=uploads
RESULT_DIR=results
WHISPER_MODEL=gpt-4o-transcribe
FILE_TTL_HOURS=24
TRANSCRIPTION_CHUNK_MINUTES=20
```

Если OpenAI должен вызываться через прокси:

```env
OPENAI_PROXY_URL=http://proxy.example.com:8080
OPENAI_PROXY_USERNAME=my_proxy_user
OPENAI_PROXY_PASSWORD=my_proxy_password
```

### 4. Запуск приложения

```bash
docker compose up --build -d
```

Проверьте:

```bash
docker compose ps
curl http://127.0.0.1:8000/health
```

Ожидаемый ответ:

```json
{"status":"ok"}
```

### 4.1. Если порт `8000` на сервере занят

Внутри контейнера приложение всегда слушает `8000`, но порт публикации на хосте настраивается через переменную `HOST_PORT` в `.env`. Если `8000` уже занят другим сервисом, укажите свободный порт, например:

```env
HOST_PORT=8090
```

После этого приложение будет доступно по `http://IP_СЕРВЕРА:8090`, а `curl` для проверки — `curl http://127.0.0.1:8090/health`. По умолчанию (если переменная не задана) используется `8000`.

### 5. Как открыть порт `8000`

Чтобы приложение открывалось по адресу `http://IP_СЕРВЕРА:8000`, должны одновременно выполняться три условия:

1. контейнер опубликован на `8000`;
2. Linux firewall пропускает `8000/tcp`;
3. cloud firewall или панель хостинга тоже пропускает `8000/tcp`.

Если на сервере используется `ufw`:

```bash
sudo ufw allow 8000/tcp
sudo ufw status
```

Если используется `firewalld`:

```bash
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
sudo firewall-cmd --list-ports
```

Если сервер в облаке, откройте `TCP 8000` еще и в панели провайдера:

- `Yandex Cloud` → Security Groups
- `AWS` → Security Groups
- `Hetzner` → Firewall
- `DigitalOcean` → Cloud Firewalls
- `Vultr` → Firewall

После этого адрес будет таким:

```text
http://IP_СЕРВЕРА:8000
```

### 6. Обратный прокси через Nginx

Если не хотите открывать `8000` напрямую, используйте Nginx.

Установка:

```bash
sudo apt update
sudo apt install -y nginx
```

Конфиг `/etc/nginx/sites-available/transcriber`:

```nginx
server {
    listen 80;
    server_name example.com;

    client_max_body_size 30M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Активация:

```bash
sudo ln -s /etc/nginx/sites-available/transcriber /etc/nginx/sites-enabled/transcriber
sudo nginx -t
sudo systemctl restart nginx
```

### 7. HTTPS через Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d example.com
```

### 8. Обновление приложения

```bash
git pull
docker compose up --build -d
```

### 9. Логи

```bash
docker compose logs -f app
```

### 10. Остановка

```bash
docker compose down
```
