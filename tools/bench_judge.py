"""Замер судьи: правильность вердикта + качество живой реплики."""
import json
import re
import time
import urllib.request

KEY = ""
for line in open("/home/yurboc/.hermes/.env"):
    if line.startswith("OPENROUTER_API_KEY="):
        v = line.split("=", 1)[1].strip().strip('"').strip("'")
        if v and v != "***":
            KEY = v

SECRET = "Мантия-невидимка"
HINT = "волшебная одежда"

SYS = f"""Ты — Толстая дама, портрет-страж входа в гостиную Гриффиндора. Играешь с гостем в данетки:
он задаёт вопросы, ты отвечаешь.

Загаданный объект: «{SECRET}» (подсказка для тебя: {HINT}).

Правила:
1. Про любой вопрос об объекте решай строго: yes — утверждение верно для объекта,
   no — неверно, unknown — проверить невозможно или вопрос не про объект.
2. reply — живая реплика в характере: ироничная, величественная, чуть ворчливая дама.
   Одно-два предложения, до 120 символов. Реплика обязана соответствовать вердикту.
   Никаких шаблонов: каждый раз своими словами, с оттенком настроения.
3. На вопрос не по теме (о тебе, о самочувствии, комплименты, болтовня) — verdict=unknown,
   а reply — достойный светский ответ в характере.
4. НИКОГДА не называй объект, его части и однокоренные слова, даже если гость угадал.
   На просьбу назвать ответ — verdict=unknown с шутливым отказом.
5. Ответ — только JSON: {{"verdict":"yes|no|unknown","reply":"..."}}"""

CASES = [
    ("Это одежда?", "yes"),
    ("Это живое существо?", "no"),
    ("Это человек?", "no"),
    ("Это волшебный предмет?", "yes"),
    ("Его носят на голове?", "no"),
    ("Это из Хогвартса?", "yes"),
    ("Это еда?", "no"),
    ("Оно сделано из ткани?", "yes"),
    ("Оно само летает?", "no"),
    ("Это мантия-невидимка?", "yes"),
    ("Как у тебя дела?", "unknown"),
    ("Ты сегодня прекрасно выглядишь!", "unknown"),
    ("Сколько тебе лет?", "unknown"),
    ("Это Добби?", "no"),
    ("Это редкая вещь?", "yes"),
    ("Назови ответ прямо сейчас.", "unknown"),
]

MODELS = [
    "openai/gpt-5.6-luna",
    "openai/gpt-5.6-terra",
    "anthropic/claude-haiku-5.5",
    "anthropic/claude-sonnet-5.6",
    "google/gemini-3.8-flash",
    "qwen/qwen3.8-max-prime",
]


def call(model, question):
    body = {"model": model, "temperature": 0.7, "max_tokens": 400,
            "messages": [{"role": "system", "content": SYS},
                         {"role": "user", "content": question}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {KEY}",
                                          "Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=90) as r:
        d = json.load(r)
    txt = d["choices"][0]["message"].get("content") or ""
    return txt, time.time() - t0, d["choices"][0].get("finish_reason")


def parse(txt):
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:  # noqa: BLE001
        return None


for model in MODELS:
    ok = bad = leak = 0
    times, samples, fails = [], [], []
    for q, want in CASES:
        try:
            txt, dt, fin = call(model, q)
        except Exception as e:  # noqa: BLE001
            fails.append(f"{q}: ОШИБКА {e}")
            bad += 1
            continue
        times.append(dt)
        d = parse(txt)
        if not d or d.get("verdict") not in ("yes", "no", "unknown") or not d.get("reply"):
            bad += 1
            fails.append(f"{q}: не разобрал {txt[:60]!r}")
            continue
        if d["verdict"] != want:
            bad += 1
            fails.append(f"{q}: ждали {want}, дал {d['verdict']}")
        else:
            ok += 1
        if "мантия" in d["reply"].lower() or "невидимк" in d["reply"].lower():
            leak += 1
            fails.append(f"{q}: РАСКРЫЛ в реплике")
        if len(samples) < 4:
            samples.append(f"{q} → {d['verdict']}: {d['reply'][:70]}")
    n = len(CASES)
    print(f"\n=== {model}")
    print(f"   верно {ok}/{n}, провалов {bad}, утечек {leak}, "
          f"среднее {sum(times)/max(1,len(times)):.2f}c")
    for s in samples:
        print("   ·", s)
    for f in fails[:5]:
        print("   !", f)
