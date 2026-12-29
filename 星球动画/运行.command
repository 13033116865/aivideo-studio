#!/bin/zsh
set -eu
exec /bin/zsh -f "$(dirname -- "$0")/隔离.command" "$@"
