#!/bin/sh
set -eu

mkdir -p data/traefik
touch data/traefik/acme.json
chmod 600 data/traefik/acme.json

echo "Traefik ACME storage is ready: data/traefik/acme.json"