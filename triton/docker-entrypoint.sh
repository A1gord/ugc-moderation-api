#!/bin/sh
set -eu

/opt/model-venv/bin/python /opt/moderation/download_models.py
exec "$@"
