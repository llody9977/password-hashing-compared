ARG PYTHON_IMAGE=python:3.12.16-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
FROM ${PYTHON_IMAGE}
LABEL org.opencontainers.image.title="Password hashing compared" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.source="https://github.com/llody9977/password-hashing-compared"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt ./
COPY wheelhouse/ /wheels/
ARG PIP_NO_INDEX=0
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: \
        --find-links=/wheels -r requirements.txt && python -m pip check
COPY passwords.py contrast.py demo.py test_passwords.py benchmark.py ./
USER 65532:65532
CMD ["python", "demo.py"]
