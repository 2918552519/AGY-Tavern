FROM python:3.11-slim

WORKDIR /app
COPY . /app

RUN useradd -m -u 1000 user \
    && mkdir -p /app/data/sessions /app/data/accounts /app/data/logs /app/data/avatars /app/data/backgrounds /app/data/novels \
    && chown -R 1000:1000 /app

USER user
ENV HOME=/home/user \
    PORT=7860 \
    AGY_CLOUD_MODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 7860
CMD ["python", "-u", "web_ui.py", "--cloud", "--port", "7860"]
