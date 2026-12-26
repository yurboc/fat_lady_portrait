FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# модель распознавания кладём в образ: работает без интернета и без докачки
# сразу все локальные модели: base, tiny и small — без докачки при первом запросе
RUN python -c "from faster_whisper import WhisperModel; \
[WhisperModel(m, device='cpu', compute_type='int8', download_root='/models') for m in ('tiny','base','small')]"

COPY app/ .
ENV PYTHONUNBUFFERED=1 HF_HOME=/models
EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
