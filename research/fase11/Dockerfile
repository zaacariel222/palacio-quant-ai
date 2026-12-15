# Laboratório da Fase 11: imagem própria, só numpy, sem credenciais, sem código do motor de ordens.
FROM python:3.12-slim
RUN pip install --no-cache-dir "numpy==2.2.6" && useradd -u 1000 -m lab
WORKDIR /lab
COPY dados.py motor.py estrategias.py estatistica.py registro.py janelas_oos.py familias.py laboratorio.py ./
USER lab
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["nice", "-n", "15", "python", "laboratorio.py"]
