FROM python:3.13-slim

WORKDIR /workdir
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN PIP_EXTRA_INDEX_URL=https://download.pytorch.org/whl/cpu \
    pip install --no-cache-dir -r requirements.txt

COPY app app
COPY config.py main.py docker-entrypoint.sh ./
RUN chmod +x docker-entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
