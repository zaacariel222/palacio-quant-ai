# Imagem DESCARTÁVEL do sandbox do engenheiro autônomo (24-R): só testes locais; nunca é implantada, nunca recebe credenciais.
# Construída uma vez (com rede) e usada depois SEM rede (`--network none`, `--pull never`).
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir pytest numpy pydantic pyyaml httpx
WORKDIR /work
