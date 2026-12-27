# Толстая дама — говорящий портрет для вечеринки по Гарри Поттеру

Портрет на мониторе слушает гостя, отвечает живым женским голосом и играет в данетки:
гость задаёт вопросы «да/нет», портрет отвечает репликой, сгенерированной языковой моделью,
и открывает «дверь», когда ответ угадан.

Распознавание и судейство идут через **OpenRouter** (облако), но можно переключить на локальный
`faster-whisper` — он лежит в образе и работает без интернета. Все **реплики портрета предзаписаны**:
в бою синтез не используется, поэтому ход занимает 1,5–5 секунд и не зависит от загрузки TTS.

```
голос гостя → VAD → WAV (с пре-роллом 1,2 с) → распознавание → судья → категория
                                     └── «погоди, дай подумать» ──┘ → готовая реплика
```

---

## 1. Что внутри

| слой | по умолчанию | резерв | почему так |
|---|---|---|---|
| распознавание | облако `google/gemini-3.7-flash` | локально `faster-whisper base` | облако точнее (0.84 против ~0.80 совпадения слов), поэтому по умолчанию оно; локальные `tiny/base/small` лежат в образе и переключаются в пульте |
| судья | `anthropic/claude-sonnet-5.6` | `openai/gpt-5.6-luna` | 16/16 верных вердиктов на контрольном наборе; реплики живые, ответ не раскрывается |
| ответы | 13 предзаписанных реплик: да/верно/всё так, нет/неверно/не так, угадал, не то, не расслышала, только да-нет, не имеет значения | — | синтез в бою не нужен; каждая реплика проверена обратным распознаванием |
| филлер | один, «погоди, дай подумать» | — | закрывает время ожидания и не повторяется |
| озвучка (офлайн) | `openai/gpt-audio-mini`, голос `nova` | — | используется только при первом старте, чтобы записать реплики |
| загадки | 110 штук в 6 категориях | — | персонажи, существа, предметы, места, зелья, заклинания |

Замеры воспроизводимы: `tools/bench_stt.py`, `tools/bench_judge.py`.

Ключевые файлы:

```
app/main.py               FastAPI: игра, распознавание, судья, озвучка, проверка провайдера
app/static/kiosk.html     портрет: WebGL (дыхание, веки, челюсть), VAD, бегущая строка
app/static/operator.html  пульт: статус, настройки, тесты, загадки
app/static/portrait.jpg   картина; app/static/masks/* — маски рта и глаз
app/static/answers/*.wav  все реплики игры (предзаписаны)
app/static/offline/*.wav  реплики «нет связи с провайдером»
app/static/icons/*        значки закладок и манифесты
tools/make_version.py     app/version.json = VERSION + git sha + дата
docker-compose.yml        сервер (порт слушает только 127.0.0.1, наружу — nginx)
docker-compose.local.yml  ноутбук
```

---

## 1.1. Статус и документы

**Финальная версия 2.1.0** — конфигурация зафиксирована 26.12.2026 после вечеринки,
прошедшей без накладок.

- [`CONFIG.md`](CONFIG.md) — эталонная рабочая конфигурация: модели, параметры, чего не делать
- [`RESTORE.md`](RESTORE.md) — поднять всё заново на новом сервере за 15 минут
- [`AUDIT.md`](AUDIT.md) — аудит: 30/30 проверок, исправленные дефекты, известные ограничения
- [`LOCAL.md`](LOCAL.md) — запуск на ноутбуке

## 1.2. Аудит

Состояние проекта, результаты проверок и список известных ограничений — в [`AUDIT.md`](AUDIT.md).
Текущая версия объявлена первой стабильной. Перед любой выкладкой:

```bash
python3 tools/audit.py http://localhost:8080    # ожидается «ИТОГ: успешно 30, провалов 0»
```

## 2. Быстрый старт на ноутбуке (Windows + Docker Desktop)

1. Поставь Docker Desktop, включи WSL2, дождись зелёного значка.
2. Распакуй архив в папку без пробелов, например `C:\fatlady`.
3. В `.env` впиши ключ `OPENROUTER_API_KEY=sk-or-v1-...` и придумай `OPERATOR_PASSWORD`.
4. Двойной клик `start-local.bat` — соберёт образ (3–6 минут в первый раз), дождётся
   `/api/health` и откроет киоск и пульт. Либо вручную:

```bash
docker compose -f docker-compose.local.yml up -d --build
# киоск: http://localhost:8080/
# пульт: http://localhost:8080/operator   (логин operator, пароль из .env)
```

Микрофон на `localhost` работает без HTTPS — это «безопасный контекст» по стандарту браузера.

Скрипты: `start-local.bat`, `kiosk-local.bat` (полный экран), `operator-local.bat`, `stop-local.bat`.

---

## 3. Установка на сервер (Ubuntu 22.04/24.04)

Нужен VPS с публичным IP, 2+ ГБ RAM, 10 ГБ диска. GPU не нужен — всё в облаке.

### 3.1 Docker

```bash
apt-get update && apt-get install -y docker.io docker-compose-v2
systemctl enable --now docker
```

### 3.2 Код и конфиг

```bash
mkdir -p /root/fat-lady && cd /root/fat-lady
git clone https://github.com/yurboc/fat_lady_portrait.git .
cp .env.example .env
nano .env
```

| переменная | зачем |
|---|---|
| `OPENROUTER_API_KEY` | ключ OpenRouter. Без него портрет скажет «меня забыли подключить» |
| `OPERATOR_PASSWORD` | пароль пульта (basic auth nginx + проверка в приложении) |
| `OPERATOR_TOKEN` | ключ входа в пульт по ссылке `?key=...` без ввода пароля |

Токен: `python3 -c "import secrets;print(secrets.token_urlsafe(18))"`.

### 3.3 Запуск

```bash
docker compose up -d --build
curl -s localhost:8080/api/health | python3 -m json.tool
```

В ответе должно быть `"provider": {"state": "ok", ...}`.

### 3.4 nginx + HTTPS + пароль на пульт

HTTPS обязателен: без него браузер не даст микрофон на домене.

```bash
apt-get install -y nginx certbot python3-certbot-nginx
cat > /etc/nginx/sites-available/fat-lady <<'NGINX'
server {
    listen 80;
    server_name ВАШ.ДОМЕН;
    return 301 https://$host$request_uri;
}
server {
    listen 443 ssl http2;
    server_name ВАШ.ДОМЕН;
    ssl_certificate     /etc/letsencrypt/live/ВАШ.ДОМЕН/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/ВАШ.ДОМЕН/privkey.pem;
    client_max_body_size 25m;

    location / {                        # киоск и игровые запросы — открыты
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_read_timeout 180s;
    }
    location = /operator {              # пульт по паролю; вход по ключу идёт через /panel
        auth_basic "Fat Lady operator";
        auth_basic_user_file /etc/nginx/.htpasswd_fatlady;
        proxy_pass http://127.0.0.1:8080;
    }
    location /ws/ {
        auth_basic "Fat Lady operator";
        auth_basic_user_file /etc/nginx/.htpasswd_fatlady;
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 3600s;
    }
}
NGINX
ln -sf /etc/nginx/sites-available/fat-lady /etc/nginx/sites-enabled/fat-lady
python3 -c "import crypt;print('operator:'+crypt.crypt('ПАРОЛЬ', crypt.mksalt(crypt.METHOD_SHA512)))" > /etc/nginx/.htpasswd_fatlady
certbot --nginx -d ВАШ.ДОМЕН --non-interactive --agree-tos --register-unsafely-without-email --redirect
nginx -t && systemctl reload nginx
```

Домена может не быть: `sslip.io` даёт обычный сертификат Let's Encrypt на IP —
например `194-87-126-144.sslip.io`.

### 3.5 Автозапуск

В compose стоит `restart: unless-stopped` — контейнер поднимается после перезагрузки.
Проверить: `docker compose ps`.

### 3.6 Адреса

| что | адрес |
|---|---|
| киоск | `https://ВАШ.ДОМЕН/` |
| пульт по паролю | `https://ВАШ.ДОМЕН/operator` |
| пульт по ключу | `https://ВАШ.ДОМЕН/panel?key=OPERATOR_TOKEN` |

Скрипты Windows: `kiosk-cloud.bat` (полный экран) и `operator-cloud.bat`
(ссылка уже с ключом — пароль вводить не нужно).

---

## 4. Инструкция другому агенту (развёртывание с нуля)

Задача: развернуть репозиторий так, чтобы работало как на эталоне. Идти по шагам,
после каждого — проверка. Модели не менять без замера.

### 4.1 Подготовка

1. `docker --version`, `docker compose version`, `nginx -v`, свободен ли 8080 (`ss -ltnp | grep 8080`).
2. Скопировать репозиторий в `/root/fat-lady`. `.env` в git нет — создать из `.env.example`.
3. Проверить в `.env`: `OPENROUTER_API_KEY`, `OPERATOR_PASSWORD`, `OPERATOR_TOKEN`.

### 4.2 Сборка

```bash
cd /root/fat-lady
docker compose build app      # 2-4 минуты
docker compose up -d app
```

**Проверка:** `curl -s localhost:8080/api/health` → `ok: true`, `provider.state: "ok"`,
`tts_cached` растёт (генерируются реплики при старте).

### 4.3 Функциональная приёмка (проходить целиком)

```bash
# 1) провайдер и ключ
curl -s localhost:8080/api/health | python3 -c "import sys,json;print(json.load(sys.stdin)['provider'])"

# 2) текстовый ход: вердикт + живая реплика + аудио
SID=$(curl -s -X POST localhost:8080/api/start -H 'Content-Type: application/json' \
  -d '{"mode":"danetki","secret":"Мантия-невидимка"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["session"]["id"])')
curl -s -X POST localhost:8080/api/text -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"text\":\"Это одежда?\"}" | python3 -m json.tool
# ожидание: verdict=yes, reply непустой, audio=/api/audio/*.wav

# 3) угадывание
curl -s -X POST localhost:8080/api/text -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"text\":\"Это мантия-невидимка?\"}" | grep -o '"solved":true'

# 4) распознавание голоса (нужен любой wav/webm с русской речью)
curl -s -X POST localhost:8080/api/ask -F session_id=$SID -F audio=@/tmp/q.webm | python3 -m json.tool
# ожидание: heard непустой, timings.stt_ms 2000-5000

# 5) защита пульта
curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/api/sessions                                        # 401
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Operator-Token: $OPERATOR_TOKEN" localhost:8080/api/sessions # 200

# 6) живой поток для пульта
curl -s -i -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" "localhost:8080/live?key=$OPERATOR_TOKEN" --max-time 5 | head -1
# ожидание: HTTP/1.1 101 Switching Protocols
```

### 4.4 Браузерная приёмка

1. `https://ДОМЕН/` — портрет в раме, кнопка «Постучать», версия в левом нижнем углу.
2. Нажать, разрешить микрофон, сказать «это одежда» — сверху побежит распознанный текст,
   затем прозвучит ответ.
3. `https://ДОМЕН/panel?key=...` — чип «провайдер: связь есть», видна сессия,
   в ленте `🎤 гость говорит → ◐ думаю → ♪ отвечаю`.

### 4.5 Чего не делать

- Не менять модели «на глаз» — сначала замер (`tools/bench_stt.py`, `tools/bench_judge.py`).
- Не возвращать локальный whisper: распознавание должно быть облачным.
- Не открывать наружу порт 8080 (в compose он слушает только `127.0.0.1`).
- Не запускать без HTTPS на домене: браузер не даст микрофон.
- Не коммитить `.env`.
- Reasoning-модели (`*-hydrogen`, `*-helium`, `*-neon`, `deepseek-v4.1-flash`) отдают пустой
  `content` при `finish_reason=length` — в роли судьи их проверять на пустоту обязательно.

### 4.6 Если провайдер недоступен из страны

`state: unreachable` в `/api/health` → портрет и пульт покажут предупреждение.
Варианты: прокси/VPN на сервере (`HTTPS_PROXY` для контейнера) или другой
OpenAI-совместимый провайдер (правится константа `API` в `app/main.py`).

---

## 5. Проверка связи с провайдером

Встроено, ставить отдельно нечего:

- фоновая проверка `GET https://openrouter.ai/api/v1/key` каждые 45 с;
- `/api/health` отдаёт `provider.state`: `ok`, `no_key`, `bad_key` (401), `no_credit` (402),
  `unreachable`;
- киоск показывает баннер сверху и произносит заранее записанную реплику
  (`/static/offline/off_*.wav`) — она звучит, даже когда провайдер недоступен;
- в пульте чип статуса, детали, задержка и кнопка «Проверить связь».

Проверить баннер вручную: `https://ДОМЕН/?net=no_key` (или `bad_key`, `unreachable`) —
страница покажет предупреждение, как при реальной аварии. Строка `?demo` рисует пример
бегущей строки без микрофона.

---

## 6. API (кратко)

| метод | путь | доступ | что делает |
|---|---|---|---|
| GET | `/` | открыт | киоск |
| GET | `/panel?key=` | ключ | пульт без пароля |
| GET | `/operator` | basic auth | пульт по паролю |
| GET | `/api/health` | открыт | здоровье + состояние провайдера |
| POST | `/api/start` | открыт | новая игра, отдаёт сессию и приветствие |
| POST | `/api/ask` | открыт | голос: multipart `session_id` + `audio` |
| POST | `/api/text` | открыт | тот же ход текстом (тесты) |
| POST | `/api/next` | открыт | следующая загадка после угадывания |
| POST | `/api/tts` | открыт | озвучить произвольный текст |
| GET | `/api/audio/{файл}` | открыт | готовый wav из кэша |
| GET | `/api/settings` | открыт | текущие настройки |
| POST | `/api/settings` | ключ/пароль | изменить настройки |
| GET | `/api/secrets` | ключ/пароль | список загадок |
| GET | `/api/sessions` | ключ/пароль | состояние сессий с ответом |
| GET | `/api/provider/check` | ключ/пароль | принудительная проверка провайдера |
| WS | `/live?key=` | ключ | поток событий для пульта |

---

## 7. Обслуживание

```bash
docker compose logs -f app            # живой лог
docker compose up -d --build app      # обновить после правок
docker compose down                   # остановить
```

- Версия на страницах — `VERSION` + git sha: `python3 tools/make_version.py` перед сборкой.
- Загадки и подсказки — `SECRETS` в `app/main.py`.
- Филлеры — `FILLERS` там же; при старте каждый проверяется обратным распознаванием
  и перезаписывается, если модель добавила лишнее.
- Кэш озвучки — том `tts-cache`; можно удалить, всё сгенерируется заново.

Пульт, две кнопки:

- **Следующая загадка** — меняет только слово, счётчик «прошло гостей» сохраняется
  (для потока «гость угадал → следующий»);
- **Новая игра** — полный сброс в той же сессии: новое слово (можно выбрать из списка),
  обнуляются вопросы, счётчик пройденных и история загадок — круг начинается заново.

## 8. Лицензия и данные

Код — для личного использования. Портрет и голос принадлежат владельцу проекта.
Реплики синтезируются облачным сервисом; текст вопросов гостей уходит провайдеру модели.
