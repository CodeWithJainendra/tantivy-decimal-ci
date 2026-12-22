FROM public.ecr.aws/d3j8x8q7/olympus-base-rust:latest

WORKDIR /app

RUN (curl -fsSL --retry 5 --retry-all-errors -o /tmp/nextest.tar.gz \
        https://github.com/nextest-rs/nextest/releases/download/cargo-nextest-0.9.146/cargo-nextest-0.9.146-x86_64-unknown-linux-gnu.tar.gz \
     && echo "682c21b777c333e96fd532e114d3a5a894e0729ab88d94c0a9f20f8419695428  /tmp/nextest.tar.gz" | sha256sum -c - \
     && tar -xzf /tmp/nextest.tar.gz -C "$CARGO_HOME/bin") \
    || cargo install --locked cargo-nextest --version '=0.9.146'

# inventory in typetag emits a legacy target_os value in doctests.
ENV RUSTDOCFLAGS='--check-cfg=cfg(target_os,values("qnx"))'

COPY . /app

# test.sh performs the baseline and the task tests without network access.
RUN cargo fetch \
    && CARGO_INCREMENTAL=0 CARGO_PROFILE_TEST_DEBUG=0 cargo build --profile test -p tantivy -p tantivy-query-grammar@0.28.0-dev -p tantivy-columnar@0.28.0-dev --lib \
    && chmod a+rx /root \
    && chmod -R a+rwX /app "$CARGO_HOME" \
    && chmod -R a+rX "$RUSTUP_HOME"

CMD ["/bin/bash"]
