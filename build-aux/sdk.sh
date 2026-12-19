#!/usr/bin/env bash
# Run commands inside the GNOME 51 SDK container (podman).
#
# Usage:
#   build-aux/sdk.sh <cmd...>          run a command in the container
#   build-aux/sdk.sh --sdk <cmd...>    run a command inside org.gnome.Sdk//51
#                                      (meson, blueprint-compiler, appstreamcli, ...)
#
# Notes:
# - The image already has org.gnome.Sdk//51, org.gnome.Platform//51 and
#   org.flatpak.Builder (/app/bin/flatpak-builder) in its system installation,
#   so nothing is downloaded. The script still installs missing parts from
#   Flathub into the user installation as a fallback.
# - HOME is /work/.flatpak/home (inside the worktree, git-ignored). The user
#   installation and caches live there and survive between runs.
# - --privileged is needed so bwrap (flatpak run, flatpak-builder) can create
#   namespaces in rootless podman. With it, bwrap works with no more flags.
# - flatpak-builder: pass --disable-rofiles-fuse (no FUSE in rootless podman).
# - No fixed container names, so many worktrees can run at the same time.
set -euo pipefail

IMAGE="${SDK_IMAGE:-ghcr.io/flathub-infra/flatpak-github-actions:gnome-51}"
RUNTIME_VERSION=51

cd "$(dirname "$0")/.."
root="$PWD"
mkdir -p "$root/.flatpak/home"

# Leave two CPU cores free.
jobs=$(( $(nproc) > 3 ? $(nproc) - 2 : 1 ))

mode=plain
if [[ "${1:-}" == "--sdk" ]]; then
  mode=sdk
  shift
fi
if [[ $# -eq 0 ]]; then
  echo "usage: $0 [--sdk] <command...>" >&2
  exit 2
fi

# Install any missing parts (no-op with the stock image).
read -r -d '' setup <<SETUP || true
set -e
have() { flatpak info "\$1//$RUNTIME_VERSION" >/dev/null 2>&1; }
need=()
have org.gnome.Sdk || need+=("org.gnome.Sdk//$RUNTIME_VERSION")
have org.gnome.Platform || need+=("org.gnome.Platform//$RUNTIME_VERSION")
if [ \${#need[@]} -gt 0 ]; then
  flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  flatpak install --user -y --noninteractive flathub "\${need[@]}"
fi
command -v flatpak-builder >/dev/null 2>&1 || \
  flatpak info org.flatpak.Builder >/dev/null 2>&1 || {
    flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
    flatpak install --user -y --noninteractive flathub org.flatpak.Builder
  }
SETUP

if [[ $mode == sdk ]]; then
  cmd=$1
  shift
  quoted=$(printf ' %q' "$@")
  inner="$setup
exec flatpak run --command=$cmd --filesystem=/work --cwd=/work org.gnome.Sdk//$RUNTIME_VERSION$quoted"
else
  quoted=$(printf ' %q' "$@")
  inner="$setup
exec$quoted"
fi

tty_flags=()
if [[ -t 0 && -t 1 ]]; then
  tty_flags=(-t)
fi

exec podman run --rm --privileged "${tty_flags[@]}" \
  -v "$root":/work:Z -w /work \
  -e HOME=/work/.flatpak/home \
  -e FLATPAK_BUILDER_N_JOBS="$jobs" \
  -e NINJA_JOBS="$jobs" \
  "$IMAGE" bash -c "$inner"
