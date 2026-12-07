ARG TRITON_BASE_IMAGE=nvcr.io/nvidia/tritonserver:25.08-py3
FROM ${TRITON_BASE_IMAGE}

ENV PYTHONUNBUFFERED=1
WORKDIR /opt/moderation
COPY triton/requirements.txt .
RUN python3 -m pip install --no-cache-dir virtualenv && \
    python3 -m virtualenv /opt/model-venv && \
    /opt/model-venv/bin/pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
COPY triton/export_model.py triton/download_models.py triton/docker-entrypoint.sh ./
COPY triton/model_repository/ /moderation-models/
RUN mkdir -p /moderation-models/rumodernbert/1 && \
    ln -s /models-cache/rumodernbert.onnx /moderation-models/rumodernbert/1/model.onnx && \
    chmod +x docker-entrypoint.sh
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["tritonserver", "--model-repository=/moderation-models", "--allow-grpc=false", "--allow-metrics=false"]
