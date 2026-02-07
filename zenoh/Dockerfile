FROM rust:1.75 as builder

RUN cargo install zenohd --version 0.10.1-rc

FROM debian:bookworm-slim
COPY --from=builder /usr/local/cargo/bin/zenohd /usr/local/bin/zenohd

COPY router.yaml /etc/zenoh/router.yaml

EXPOSE 7447/tcp 7447/udp 7446/udp

CMD ["zenohd", "-c", "/etc/zenoh/router.yaml"]
