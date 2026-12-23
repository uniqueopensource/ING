FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7
LABEL org.opencontainers.image.source="https://github.com/uniqueopensource/ING" \
      org.opencontainers.image.version="0.1.2" \
      org.opencontainers.image.revision="28f93b6f55e82426b187598fcc4bc10d78228e90" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="ING CLI" \
      org.opencontainers.image.description="Local requirement graphs and artifact change-impact planning"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
COPY requirements.txt /tmp/ing-requirements.txt
RUN python -m pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes -r /tmp/ing-requirements.txt \
    && rm /tmp/ing-requirements.txt \
    && groupadd --gid 10001 ing \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin ing \
    && mkdir /work && chown 10001:10001 /work
USER 10001:10001
WORKDIR /work
ENTRYPOINT ["ing"]
CMD ["--help"]
