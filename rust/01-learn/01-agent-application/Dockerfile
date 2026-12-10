FROM rust:1.96-bookworm AS builder

WORKDIR /workshop
COPY Cargo.toml Cargo.lock ./
COPY src ./src
COPY examples ./examples
RUN cargo build --locked --release --features bedrock,anthropic,openai --example persist_conversations

FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 strands

WORKDIR /app
COPY --from=builder /workshop/target/release/examples/persist_conversations /usr/local/bin/strands-support
COPY web ./web

ENV HOST=0.0.0.0 \
    PORT=8000 \
    WEB_DIR=/app/web \
    SESSION_DIR=/app/data/sessions

RUN mkdir -p /app/data \
    && chown -R strands:strands /app

USER strands
EXPOSE 8000 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD curl --fail --silent "http://127.0.0.1:${PORT}/health" >/dev/null || exit 1

ENTRYPOINT ["/usr/local/bin/strands-support"]
