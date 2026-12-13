FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[server]"
COPY config ./config
RUN useradd --create-home app && mkdir data && chown app data
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=4)"
# Sozinha, a imagem roda API e trabalhador juntos; no Compose eles ficam separados.
CMD ["uvicorn", "palacio.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
