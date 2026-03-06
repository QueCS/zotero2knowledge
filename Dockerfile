FROM python:3.13-slim as builder
WORKDIR /zotero2knowledge
COPY requirements.txt .
RUN pip install --user -r requirements.txt

FROM python:3.13-slim
WORKDIR /home/zkuser/zotero2knowledge
RUN apt-get update && \
    apt-get upgrade --no-install-recommends -y && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /home/zkuser/.local
COPY --chown=zkuser:zkuser src/ ./src/
COPY --chown=zkuser:zkuser utils/ ./utils/
COPY --chown=zkuser:zkuser config.toml ./config.toml

RUN useradd -m zkuser && \
    mkdir -p logs && \
    chown zkuser:zkuser logs
USER zkuser

CMD ["python", "src/main.py"]