FROM python:3.11-slim

WORKDIR /lab

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py .

ENV PYTHONPATH=/lab
ENV PYTHONUNBUFFERED=1

# Volume para checkpoints persistentes
VOLUME ["/lab/data"]

# CMD padrão: ranking rápido. Para experimentos longos, sobrescrever.
CMD ["python", "run_all.py"]
