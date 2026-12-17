FROM python:3.11-slim

WORKDIR /lab

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py .

ENV PYTHONPATH=/lab
ENV PYTHONUNBUFFERED=1

VOLUME ["/lab/results"]

# Comandos independentes:
# docker run quant-lab pytest          # testes
# docker run quant-lab experiment      # experimentos
# docker run quant-lab evaluate        # avaliação de agentes
ENTRYPOINT ["python", "-m"]
CMD ["pytest", "test_modules.py", "test_evaluator.py", "-v"]
