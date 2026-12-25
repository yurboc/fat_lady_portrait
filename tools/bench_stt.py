"""Замер точности облачного распознавания: 4 фрагмента с известным текстом."""
import base64
import json
import subprocess
import time
import urllib.request

SRC = "/home/yurboc/.hermes/attachments/voice-message-57deb171-63ce-4d00-9ee9-11672a5ab898.m4a"
KEY = ""
for line in open("/home/yurboc/.hermes/.env"):
    if line.startswith("OPENROUTER_API_KEY="):
        v = line.split("=", 1)[1].strip().strip('"').strip("'")
        if v and v != "***":
            KEY = v

TRUTH = {
    "7.4": ("6.0", "Говори нормальным моим голосом. Вот тем, которым я говорю сейчас."),
    "17.4": ("6.0", "Переделай этот образец в фразу, которую ты сам придумаешь."),
    "30.4": ("6.0", "Эту озвучку передай мне в виде звукового файла."),
    "43.4": ("7.0", "Клонируй голос, тембр, интонации, максимально чётко и максимально достоверно."),
}
MODELS = [
    "google/gemini-3.5-flash-lite",
    "google/gemini-3.8-flash",
    "google/gemini-3.7-flash",
    "openai/gpt-audio-mini",
    "openai/gpt-audio",
    "qwen/qwen3.8-omni-flash",
    "xiaomi/mimo-v2.6-pro",
    "mistralai/voxtral-small-24b-2507",
]

slices = {}
for ss, (dur, truth) in TRUTH.items():
    out = f"/tmp/stt_{ss}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", ss, "-t", dur, "-i", SRC,
                    "-ac", "1", "-ar", "16000", out], check=True)
    slices[ss] = (out, truth)


def words(t):
    return set(t.lower().replace(",", "").replace(".", "").replace("ё", "е").split())


def score(got, truth):
    tw = words(truth)
    return len(tw & words(got)) / len(tw) if tw else 0


def ask(model, path, fmt="wav"):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    body = {"model": model, "max_tokens": 300, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": "Транскрибируй речь дословно по-русски. Верни только текст."},
                {"type": "input_audio", "input_audio": {"data": b64, "format": fmt}}]}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {KEY}",
                                          "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            d = json.load(r)
        txt = d["choices"][0]["message"].get("content") or ""
        return txt.strip(), time.time() - t0, d["choices"][0].get("finish_reason")
    except Exception as e:  # noqa: BLE001
        return f"ERR {e}", time.time() - t0, "-"


print(f"{'модель':34s} {'ср.точность':>11s} {'ср.время':>9s}  провалы")
for m in MODELS:
    total, times, fails = 0.0, [], []
    for ss, (path, truth) in slices.items():
        txt, dt, fin = ask(m, path)
        sc = score(txt, truth) if not txt.startswith("ERR") else 0
        total += sc
        times.append(dt)
        if sc < 0.8:
            fails.append(f"[{ss}] {txt[:48]!r}")
    n = len(slices)
    print(f"{m:34s} {total/n:11.2f} {sum(times)/n:8.2f}c  {'; '.join(fails)[:90]}")
