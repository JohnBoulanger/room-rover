#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
script=$1
shift
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$HOME/venvs/ai-car-perception}"
export GALLIUM_DRIVER=d3d12
export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
mkdir -p "$HOME/ai-car-perception"
cd "$HOME/ai-car-perception"
exec uv run --project "$here" --locked python "$here/$script" "$@"
