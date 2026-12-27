# Восстановление на новом сервере

Сервер, на котором игра проходила, удаляется. Всё нужное лежит в репозитории,
кроме ключа — его надо взять из своего `.env` (или создать новый на openrouter.ai).

## Что понадобится

- VPS с Ubuntu 22.04/24.04, 2+ ГБ RAM, 10 ГБ диска, публичный IP;
- ключ OpenRouter;
- 15 минут времени.

## Шаги

```bash
# 1. код
mkdir -p /root/fat-lady && cd /root/fat-lady
git clone https://github.com/yurboc/fat_lady_portrait.git .

# 2. конфигурация
cp .env.example .env && nano .env
#   OPENROUTER_API_KEY=sk-or-v1-...
#   OPERATOR_PASSWORD=...            (придумать)
#   OPERATOR_TOKEN=...                (python3 -c "import secrets;print(secrets.token_urlsafe(18))")

# 3. Docker и запуск
apt-get update && apt-get install -y docker.io docker-compose-v2
systemctl enable --now docker
docker compose up -d --build          # 3-6 минут: образ 2,16 ГБ с моделями

# 4. проверка
curl -s localhost:8080/api/health | python3 -m json.tool
# ожидается: "provider": {"state": "ok"}

# 5. HTTPS и пароль на пульт (обязательно — иначе браузер не даст микрофон)
apt-get install -y nginx certbot python3-certbot-nginx
# конфиг nginx — раздел 3.4 в README
certbot --nginx -d ВАШ.ДОМЕН --non-interactive --agree-tos --register-unsafely-without-email --redirect

# 6. полная приёмка
python3 tools/audit.py http://localhost:8080     # ожидается «ИТОГ: успешно 30, провалов 0»
```

## Приёмка в браузере

1. `https://ДОМЕН/` — портрет, кнопка «Постучать», версия в левом нижнем углу.
2. Сказать «это одежда» — сверху побежит распознанный текст, затем прозвучит ответ.
3. `https://ДОМЕН/panel?key=ТОКЕН` — чип «провайдер: связь есть», слово в строке «загадано»,
   кнопки «Следующая загадка» / «Новая игра» меняют слово и в строке, и в списке.

## Что должно совпасть с эталоном

Сверься с [`CONFIG.md`](CONFIG.md): модели, VAD 900 мс / 2.4×, 110 загадок, 13 реплик,
один филлер. Всё это — умолчания в коде, отдельно настраивать не нужно.

## Чего точно не хватит без интернета

Судья и озвучка живут в OpenRouter. Без сети портрет честно скажет «нет связи с провайдером»
(баннер и готовая реплика), а распознавание продолжит работать локально — оно в образе.
