# The starter corpus image (ADR-1707): `FROM scratch` plus one static copy
# binary and the corpus. The seeder's initContainer runs
# `/seeds-export /out` to copy `/seeds` into an emptyDir.

# `:latest` is deliberate: the shared bases are built, scanned, signed and
# digest-pinned by the base-images workflow (D61, D63); the seeder chart pins
# THIS image by digest (D65).
# hadolint ignore=DL3007
FROM ghcr.io/yadgarhq/rust-build:latest AS exporter
WORKDIR /app
COPY scripts/seeds-export/ .
RUN cargo build --release --target x86_64-unknown-linux-musl \
 && cp target/x86_64-unknown-linux-musl/release/seeds-export /seeds-export

# The corpus is validated and its manifest built inside the image build, so a
# release cannot ship a corpus `make check` refuses.
FROM python:3.13-alpine AS corpus
WORKDIR /src
RUN pip install --no-cache-dir pyyaml==6.0.3
COPY scripts/seeds.py scripts/seeds.py
COPY content/ content/
RUN python scripts/seeds.py build --root /src --out /seeds

FROM scratch
COPY --from=exporter /seeds-export /seeds-export
COPY --from=corpus /seeds /seeds
USER 65532:65532
ENTRYPOINT ["/seeds-export"]
CMD ["/out"]
