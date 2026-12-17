FROM public.ecr.aws/lambda/provided:al2023 AS build

RUN dnf install -y gcc gcc-c++ cmake make perl tar gzip && dnf clean all
RUN curl --proto '=https' --tlsv1.2 -fsSLo /tmp/rustup.sh https://sh.rustup.rs \
    && sh /tmp/rustup.sh -y --profile minimal --default-toolchain 1.96.0 \
    && rm /tmp/rustup.sh

ENV PATH="/root/.cargo/bin:${PATH}"
WORKDIR /build
COPY Cargo.toml Cargo.lock review-prompt.md ./
COPY src/ src/
RUN cargo build --release --locked --features hosted --bin ergo-pr-reviewer-lambda

FROM public.ecr.aws/lambda/provided:al2023

RUN dnf install -y git ca-certificates && dnf clean all
COPY --from=build /build/target/release/ergo-pr-reviewer-lambda /var/task/bootstrap

ENTRYPOINT ["/var/task/bootstrap"]
CMD ["worker"]
