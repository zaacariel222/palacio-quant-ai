FROM python:3.11-slim

WORKDIR /lab

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py .

ENV PYTHONPATH=/lab
ENV PYTHONUNBUFFERED=1

VOLUME ["/lab/results"]

CMD ["python", "-m", "pytest", "test_modules.py", "-v"]
