# zomboid-portal: web control panel for a Project Zomboid dedicated server
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY zportal ./zportal

EXPOSE 8080
VOLUME ["/data", "/backups"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/login', timeout=4)" || exit 1

# gthread workers: long tasks (backups, restores) never block the pages
CMD ["gunicorn", "--worker-class", "gthread", "--workers", "2", "--threads", "8", "--timeout", "300", \
     "--bind", "0.0.0.0:8080", "--access-logfile", "-", "--forwarded-allow-ips", "*", "zportal:app"]

LABEL org.opencontainers.image.title="zomboid-portal" \
      org.opencontainers.image.description="Web control panel for a Project Zomboid dedicated server" \
      org.opencontainers.image.source="https://github.com/migueltmt/zomboid-portal" \
      org.opencontainers.image.licenses="MIT"
