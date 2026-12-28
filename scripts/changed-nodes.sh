#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Print the nodes whose files changed since BASE, for the CI. All nodes if BASE is unknown.
# Usage: scripts/changed-nodes.sh [BASE]
set -eu

cd "$(git rev-parse --show-toplevel)"
base="${1:-no-base}"

# git diff also fails on an unknown base, and that counts as a change.
changed() {
    ! git diff --quiet "$base...HEAD" -- "$@" ':!*.md' \
        .forgejo/workflows/ci.yaml scripts/changed-nodes.sh scripts/check-coverage.py scripts/coverage.sh
}

if changed shared small-node third-party ':!small-node/docs'; then printf 'small '; fi
if changed large-node/fprime shared small-node/west.yml small-node/zephyr; then printf 'large '; fi
echo
