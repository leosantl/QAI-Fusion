# Build context is the repo root (see docker-compose.yml), because the API
# depends on the editable-installed engine packages under engines/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY engines/ai-engine engines/ai-engine
COPY engines/quantum-engine engines/quantum-engine
COPY engines/qml-engine engines/qml-engine
COPY engines/optimization-engine engines/optimization-engine
COPY apps/api/requirements.txt apps/api/requirements.txt

# pip resolves the `-e ../../engines/...` paths in requirements.txt relative
# to the current working directory, so install from apps/api (mirrors local
# dev, where requirements.txt is installed from inside apps/api too).
WORKDIR /app/apps/api
RUN pip install --no-cache-dir -r requirements.txt
WORKDIR /app

COPY apps/api apps/api

WORKDIR /app/apps/api

RUN chmod +x docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
