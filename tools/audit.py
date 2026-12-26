"""Полный аудит работающего сервиса: доступ, ошибки, лимиты, поток, статика."""
import json
import socket
import ssl
import struct
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
TOK = ""
try:
    for line in open("/root/fat-lady-v2/.env"):
        if line.startswith("OPERATOR_TOKEN="):
            TOK = line.split("=", 1)[1].strip()
except OSError:
    pass
H = {"X-Operator-Token": TOK}
ok = bad = 0


def check(name, cond, extra=""):
    global ok, bad
    ok += bool(cond)
    bad += not cond
    print(f"{'✓' if cond else '✗'} {name}{(' — ' + extra) if extra else ''}")


def req(path, payload=None, headers=None, raw=None, ctype=None, timeout=120):
    h = dict(headers or {})
    data = None
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload).encode()
        h.setdefault("Content-Type", "application/json")
    if ctype:
        h["Content-Type"] = ctype
    r = urllib.request.Request(BASE + path, data=data, headers=h)
    def parse(body):
        try:
            return json.loads(body)
        except Exception:  # noqa: BLE001
            return {}

    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, parse(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, parse(e.read())


print("=== 1. здоровье и провайдер")
st, h = req("/api/health")
check("health 200", st == 200)
check("ключ на месте", h.get("key") is True)
check("провайдер ok", h.get("provider", {}).get("state") == "ok",
      f"{h.get('provider', {}).get('latency_ms')} мс")
check("версия отдаётся", req("/api/version")[1].get("version") not in (None, ""))

print("\n=== 2. доступ: что закрыто, что открыто")
check("киоск открыт", req("/")[0] == 200)
check("/api/health открыт", st == 200)
check("/panel открывается по ссылке", req(f"/panel?key={TOK}")[0] == 200)
s_no, _ = req("/api/sessions")
s_yes, d_yes = req("/api/sessions", headers=H)
check("сессии без ключа — 401", s_no == 401, str(s_no))
check("сессии с ключом — 200", s_yes == 200)
check("ответ не утекает без ключа", req("/api/secrets")[0] == 401)
check("загадок 100+", len(req("/api/secrets", headers=H)[1]) >= 100,
      str(len(req("/api/secrets", headers=H)[1])))
check("настройки меняются только с ключом", req("/api/settings", {"patch": {}})[0] == 401)

print("\n=== 3. ошибки и границы")
check("несуществующая сессия — 404",
      req("/api/text", {"session_id": "нет-такой", "text": "это человек?"})[0] == 404)
sid = req("/api/start", {"mode": "danetki", "secret": "Мантия-невидимка"})[1]["session"]["id"]
b = uuid.uuid4().hex
empty = (f"--{b}\r\nContent-Disposition: form-data; name=\"session_id\"\r\n\r\n{sid}\r\n"
         f"--{b}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"q.webm\"\r\n"
         f"Content-Type: audio/webm\r\n\r\n").encode() + b"not-audio" + f"\r\n--{b}--\r\n".encode()
st_e, d_e = req("/api/ask", raw=empty, ctype=f"multipart/form-data; boundary={b}")
check("мусор вместо аудио — 4xx, сервис жив", 400 <= st_e < 500, str(st_e))
check("после ошибки сервис отвечает", req("/api/health")[0] == 200)
check("очень длинный текст не роняет", req("/api/text", {"session_id": sid, "text": "а" * 2000})[0] in (200, 422))

print("\n=== 4. игра")
st, d = req("/api/text", {"session_id": sid, "text": "Это одежда?"})
check("ответ да на одежду", d.get("intent") == "yes", f"{d.get('intent')} → {d.get('audio','').split('/')[-1]}")
check("аудио существует", req(d.get("audio", "/api/audio/none"))[0] == 200)
st, d2 = req("/api/text", {"session_id": sid, "text": "Это мантия-невидимка?"})
check("угадывание засчитано", d2.get("solved") is True)
st, d3 = req("/api/next", {"session_id": sid, "text": ""})
check("следующая загадка без пароля — 200", st == 200)
ses = [x for x in req("/api/sessions", headers=H)[1] if x["id"] == sid]
check("новая загадка выдана, счётчики сброшены", ses and ses[0]["asked"] == 0 and ses[0]["solved"] is False)

print("\n=== 5. живой поток")
hostport = BASE.split("//")[1].split("/")[0]
host, _, hport = hostport.partition(":")
use_tls = BASE.startswith("https")
port = int(hport) if hport else (443 if use_tls else 80)
sock = socket.create_connection((host, port), timeout=15)
if use_tls:
    sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
key = "dGhlIHNhbXBsZSBub25jZQ=="
sock.sendall((f"GET /live?key={TOK} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
              f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
buf = b""
while b"\r\n\r\n" not in buf:
    buf += sock.recv(65536)
head, rest = buf.split(b"\r\n\r\n", 1)
check("websocket — 101", b"101" in head.split(b"\r\n")[0], head.split(b"\r\n")[0].decode())
sock.close()

print("\n=== 6. статика и файлы реплик")
for path in ("/static/answers/filler.wav", "/static/answers/solved.wav",
             "/static/offline/off_unreachable.wav", "/static/icons/lady.ico",
             "/static/icons/panel-32.png", "/static/portrait.jpg", "/static/masks/mouth.png"):
    check(f"{path} отдаётся", req(path)[0] == 200)

print("\n=== 7. скорость")
t0 = time.time()
req("/api/text", {"session_id": sid, "text": "Это живое существо?"})
check("ход текстом быстрее 4 с", time.time() - t0 < 4, f"{time.time() - t0:.2f} c")

print(f"\nИТОГ: успешно {ok}, провалов {bad}")
sys.exit(1 if bad else 0)
