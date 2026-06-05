FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends jq && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY apex.py /usr/local/bin/apex
RUN chmod 0755 /usr/local/bin/apex && adduser --disabled-password --gecos "" student && chown -R student:student /workspace

USER student
ENV APEX_WORKSPACE=/workspace
CMD ["/bin/sh"]
