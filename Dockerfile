FROM python:3.12.14-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=platform_app.settings_production \
    RTCVARSIM_DATA_DIR=/runtime/data RTCVARSIM_RUNS_DIR=/runtime/runs
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 rtc && useradd --uid 10001 --gid rtc --no-create-home rtc \
    && mkdir -p /runtime/runs && chown rtc:rtc /runtime/runs
COPY . .
USER rtc
EXPOSE 8765
CMD ["gunicorn", "platform_app.wsgi:application", "--bind", "0.0.0.0:8765", "--workers", "1", "--threads", "1", "--timeout", "300", "--access-logfile", "-"]
