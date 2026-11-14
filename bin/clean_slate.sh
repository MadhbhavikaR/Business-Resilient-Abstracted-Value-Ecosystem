#!/usr/bin/env bash
set -euo pipefail
find ~/.brave -mindepth 1 ! -path "$HOME/.brave/config.yaml" -delete && bin/brave.sh