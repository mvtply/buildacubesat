# SPDX-License-Identifier: Apache-2.0
#
# Runner for the end-to-end protocol validation. Carries Renode and the CAN
# tooling only; SBC and selected MCU artifacts are built elsewhere and mounted
# in, so this image does not duplicate the Zephyr SDK or the F Prime
# toolchain that bac-fbuild already provides.

# Match this to the libc used to build the mounted native SBC executable.
ARG BASE_IMAGE=debian:bookworm-slim
FROM ${BASE_IMAGE}

ENV DEBIAN_FRONTEND=noninteractive

# iproute2 and can-utils create and observe the virtual bus. mono-complete is
# what Renode's portable release runs on. python3 runs the checks.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl xz-utils \
        iproute2 can-utils \
        python3 \
        mono-complete \
        libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Renode 1.16.1 is the version the Robot suites under small-node/renode are
# validated against, and the BacStmCan compatibility model in #113 was written
# for its STMCAN behaviour. Pin it rather than tracking latest.
ARG RENODE_VERSION=1.16.1
RUN curl -fsSL -o /tmp/renode.tar.gz \
      "https://github.com/renode/renode/releases/download/v${RENODE_VERSION}/renode-${RENODE_VERSION}.linux-portable.tar.gz" \
    && mkdir -p /opt/renode \
    && tar xzf /tmp/renode.tar.gz -C /opt/renode --strip-components=1 \
    && rm /tmp/renode.tar.gz \
    && ln -s /opt/renode/renode /usr/local/bin/renode

WORKDIR /work
