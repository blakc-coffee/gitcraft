# GitCraft hosted image: Python standard library + Git, nothing else.
# Run (labs on tmpfs, no outbound network needed, read-only root filesystem):
#   docker build -t gitcraft .
#   docker run --rm -p 127.0.0.1:8765:8765 --read-only \
#     --tmpfs /labs:rw,size=512m,mode=1777 --tmpfs /tmp:rw,size=16m \
#     --cap-drop ALL --security-opt no-new-privileges --pids-limit 256 --memory 512m \
#     -e GITCRAFT_ORIGINS=https://gitcraft.example.com gitcraft
# Put Caddy (see Caddyfile) in front for TLS. Attach the container only to the
# proxy's internal network (docker network create --internal) so it has no egress.
# On Render (free plan) see render.yaml: Render provides HTTPS, PORT and the public URL.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 gitcraft \
 && mkdir /labs && chown gitcraft:gitcraft /labs

WORKDIR /app
COPY gitcraft ./gitcraft

# No GITCRAFT_PORT here: the server uses the platform's PORT (Render sets 10000), else 8765.
ENV GITCRAFT_BIND=0.0.0.0 \
    GITCRAFT_LABS_DIR=/labs \
    GITCRAFT_TRUST_PROXY=1 \
    PYTHONDONTWRITEBYTECODE=1

USER gitcraft
EXPOSE 8765
CMD ["python", "-S", "-m", "gitcraft.server"]
