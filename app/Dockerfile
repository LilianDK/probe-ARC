# Docker Hardened Images: kostenlos, brauchen aber einmal eine Anmeldung: docker login dhi.io
FROM dhi.io/uv:0-debian13 AS uv

# Bau-Stufe: mit Shell, läuft als root
FROM dhi.io/python:3.12-debian13-dev AS build
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never
COPY --from=uv /usr/local/bin/uv /usr/local/bin/uv
COPY requirements.txt .
RUN uv venv --python /usr/bin/python3.12 /opt/venv && uv pip install --python /opt/venv -r requirements.txt
RUN mkdir /leer

# Laufzeit-Stufe: ohne Shell und apt (pip bringt das Basis-Image mit), läuft als Benutzer nonroot (65532)
FROM dhi.io/python:3.12-debian13
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH
WORKDIR /srv
COPY --from=build /opt/venv /opt/venv
COPY --from=build --chown=65532:65532 /leer /data
COPY . .
USER 65532:65532
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
