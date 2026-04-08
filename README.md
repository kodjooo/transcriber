# Transcriber

Веб-сервис на FastAPI для загрузки аудиофайлов, транскрибации через OpenAI (`gpt-4o-transcribe`) и скачивания результата в формате `.txt`.

## Что умеет сервис

- загрузка аудиофайлов форматов `mp3`, `mp4`, `mpeg`, `mpga`, `m4a`, `wav`, `webm`;
- запуск транскрибации без перезагрузки страницы;
- автоматическое разбиение длинных аудиофайлов на чанки по 20 минут с последовательной обработкой;
- polling статуса обработки;
- скачивание готового `.txt` файла в UTF-8.

## Запуск только через Docker Desktop

1. Убедитесь, что Docker Desktop запущен.
2. Заполните `.env` на основе `.env.example`.
3. Укажите реальный `OPENAI_API_KEY`.
4. Выполните команду:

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
- `OPENAI_PROXY_URL` — URL прокси для запросов в OpenAI.
- `OPENAI_PROXY_USERNAME` — логин прокси, если требуется.
- `OPENAI_PROXY_PASSWORD` — пароль прокси, если требуется.
- `MAX_FILE_SIZE_MB` — максимальный размер файла в мегабайтах.
- `UPLOAD_DIR` — каталог хранения исходных файлов.
- `RESULT_DIR` — каталог хранения результатов.
- `WHISPER_MODEL` — модель транскрибации, по умолчанию используется `gpt-4o-transcribe`.
- `FILE_TTL_HOURS` — срок хранения временных файлов до автоматической очистки.
- `TRANSCRIPTION_CHUNK_MINUTES` — длина одного чанка длинного аудио при последовательной транскрибации.

## Развертывание на удаленном сервере

### 1. Подготовка сервера

Нужен Linux-сервер с публичным IP-адресом. Установите:

- `Docker Engine`
- `Docker Compose Plugin`
- `git`

Проверьте, что все доступно:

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

Создайте файл `.env` из шаблона:

```bash
cp .env.example .env
```

Заполните в `.env` как минимум:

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

Если OpenAI должен вызываться через прокси, заполните:

```env
OPENAI_PROXY_URL=http://proxy.example.com:8080
OPENAI_PROXY_USERNAME=my_proxy_user
OPENAI_PROXY_PASSWORD=my_proxy_password
```

### 4. Запуск приложения

В корне проекта выполните:

```bash
docker compose up --build -d
```

Проверьте, что контейнер поднялся:

```bash
docker compose ps
curl http://127.0.0.1:8000/health
```

Ожидаемый ответ:

```json
{"status":"ok"}
```

### 5. Как открыть порт `8000`

Если хотите заходить в приложение напрямую по IP сервера, нужно открыть входящий TCP-порт `8000`.

После открытия портов приложение будет доступно по адресу:

```text
http://IP_СЕРВЕРА:8000
```

#### Вариант A. `ufw`

Если на сервере используется `ufw`:

```bash
sudo ufw allow 8000/tcp
sudo ufw status
```

#### Вариант B. `firewalld`

Если используется `firewalld`:

```bash
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
sudo firewall-cmd --list-ports
```

#### Вариант C. Облачный firewall

Если сервер развернут в облаке, откройте порт еще и в панели провайдера:

- `Yandex Cloud` — Security Groups
- `AWS` — Security Groups
- `Hetzner` — Firewall
- `DigitalOcean` — Cloud Firewalls
- `Vultr` — Firewall

Обычно нужно разрешить:

- протокол `TCP`
- порт `8000`
- источник `0.0.0.0/0`, если нужен доступ из интернета

### 6. Как настроить обратный прокси через Nginx

Если не хотите открывать `8000` наружу, лучше использовать обратный прокси.

Схема:

- снаружи открыты только `80` и/или `443`
- `Nginx` принимает запросы
- `Nginx` проксирует их на `127.0.0.1:8000`

#### Установка Nginx

```bash
sudo apt update
sudo apt install -y nginx
```

#### Конфигурация Nginx

Создайте файл:

```bash
sudo nano /etc/nginx/sites-available/transcriber
```

Вставьте:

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

Замените `example.com` на ваш домен или IP-адрес сервера.

Активируйте конфигурацию:

```bash
sudo ln -s /etc/nginx/sites-available/transcriber /etc/nginx/sites-enabled/transcriber
sudo nginx -t
sudo systemctl restart nginx
```

После этого приложение будет доступно через:

```text
http://example.com
```

#### Открытие портов для Nginx

Если используется `ufw`:

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw status
```

### 7. HTTPS через Let's Encrypt

Если у вас есть домен, лучше сразу включить HTTPS.

Установите Certbot:

```bash
sudo apt install -y certbot python3-certbot-nginx
```

Запустите выпуск сертификата:

```bash
sudo certbot --nginx -d example.com
```

После этого Certbot сам обновит конфигурацию Nginx и включит HTTPS.

### 8. Обновление приложения

Для обновления сервиса выполните:

```bash
git pull
docker compose up --build -d
```

### 9. Просмотр логов

```bash
docker compose logs -f app
```

### 10. Остановка сервиса

```bash
docker compose down
```
