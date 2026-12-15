FROM python:3.11-slim

WORKDIR /app
COPY . /app

# Keep a clean image copy of built-in data assets so mounting a Persistent Volume
# at /app/data never hides built-in scenarios/characters/lorebooks and never wipes user saves.
RUN cp -a /app/data /app/data_seed \
    && mkdir -p /app/data/sessions /app/data/accounts /app/data/logs /app/data/avatars /app/data/backgrounds /app/data/novels

ENV PORT=7860 \
    AGY_CLOUD_MODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 7860
CMD ["python", "-u", "docker_entrypoint.py"]
