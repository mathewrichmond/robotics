#!/usr/bin/env bash
# setup-wsl2-docker.sh
# Run inside WSL2 Ubuntu to configure Docker + NVIDIA Container Toolkit
# + Docker buildx for ARM64 cross-compilation (Jetson targets)
#
# Usage:
#   bash scripts/setup/setup-wsl2-docker.sh
#   bash scripts/setup/setup-wsl2-docker.sh --dry-run

set -euo pipefail

DRY_RUN=false
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=true

step()  { echo -e "\n\033[36m==> $*\033[0m"; }
ok()    { echo -e "    \033[32m[OK]\033[0m $*"; }
warn()  { echo -e "    \033[33m[WARN]\033[0m $*"; }
info()  { echo -e "    \033[90m$*\033[0m"; }
run()   { if $DRY_RUN; then info "[DRY RUN] $*"; else eval "$*"; fi; }

$DRY_RUN && echo -e "\n\033[35m[DRY RUN MODE - no changes will be made]\033[0m\n"

# ─────────────────────────────────────────────────────────────────────────────
# 1. Docker Desktop health check
# ─────────────────────────────────────────────────────────────────────────────
step "Checking Docker"

if docker info &>/dev/null; then
    DOCKER_VER=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "unknown")
    ok "Docker is running (server $DOCKER_VER)"
else
    warn "Docker daemon not responding."
    info "Make sure Docker Desktop is running on Windows with WSL2 integration enabled."
    info "Docker Desktop → Settings → Resources → WSL Integration → Enable for Ubuntu"
    exit 1
fi

# ─────────────────────────────────────────────────────────────────────────────
# 2. NVIDIA Container Toolkit
# ─────────────────────────────────────────────────────────────────────────────
step "Installing NVIDIA Container Toolkit"

if nvidia-smi &>/dev/null; then
    ok "nvidia-smi found: $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
else
    warn "nvidia-smi not accessible from WSL2."
    info "Ensure NVIDIA drivers are installed on Windows and WSL2 GPU support is enabled."
    info "See: https://docs.nvidia.com/cuda/wsl-user-guide/"
fi

if dpkg -l | grep -q nvidia-container-toolkit 2>/dev/null; then
    ok "NVIDIA Container Toolkit already installed"
else
    info "Installing nvidia-container-toolkit..."
    run "curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg"
    run "curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
        | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
        | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list"
    run "sudo apt-get update -qq"
    run "sudo apt-get install -y nvidia-container-toolkit"
    run "sudo nvidia-ctk runtime configure --runtime=docker"
    run "sudo systemctl restart docker 2>/dev/null || true"
    ok "NVIDIA Container Toolkit installed"
fi

# Validate GPU in container
step "Validating GPU access in Docker"
if $DRY_RUN; then
    info "[DRY RUN] Would run: docker run --rm --gpus all nvidia/cuda:12.2-base-ubuntu22.04 nvidia-smi"
else
    if docker run --rm --gpus all nvidia/cuda:12.2-base-ubuntu22.04 nvidia-smi &>/dev/null; then
        ok "GPU accessible inside Docker containers"
    else
        warn "GPU not accessible in Docker. Check NVIDIA Container Toolkit configuration."
        info "  sudo nvidia-ctk runtime configure --runtime=docker"
        info "  sudo systemctl restart docker"
    fi
fi

# ─────────────────────────────────────────────────────────────────────────────
# 3. Docker buildx for ARM64 (Jetson cross-compilation)
# ─────────────────────────────────────────────────────────────────────────────
step "Setting up Docker buildx for ARM64 cross-compilation"

# Install QEMU binfmt handlers
if $DRY_RUN; then
    info "[DRY RUN] Would install QEMU binfmt for ARM64 emulation"
else
    docker run --privileged --rm tonistiigi/binfmt --install all
    ok "QEMU binfmt handlers installed (arm64, arm, etc.)"
fi

# Create/reuse the robotics buildx builder
BUILDER_NAME="robotics-builder"
if docker buildx ls 2>/dev/null | grep -q "$BUILDER_NAME"; then
    ok "buildx builder '$BUILDER_NAME' already exists"
    run "docker buildx use $BUILDER_NAME"
else
    run "docker buildx create --name $BUILDER_NAME --driver docker-container --use"
    run "docker buildx inspect --bootstrap"
    ok "buildx builder '$BUILDER_NAME' created and bootstrapped"
fi

# Confirm ARM64 is available
if $DRY_RUN; then
    info "[DRY RUN] Would verify arm64 platform support"
else
    PLATFORMS=$(docker buildx inspect --bootstrap 2>/dev/null | grep Platforms | head -1 || echo "")
    if echo "$PLATFORMS" | grep -q "linux/arm64"; then
        ok "linux/arm64 platform available: $PLATFORMS"
    else
        warn "linux/arm64 not listed in buildx platforms: $PLATFORMS"
    fi
fi

# ─────────────────────────────────────────────────────────────────────────────
# 4. ghcr.io login
# ─────────────────────────────────────────────────────────────────────────────
step "GitHub Container Registry (ghcr.io) login"

if docker system info 2>/dev/null | grep -q "ghcr.io"; then
    ok "Already logged into ghcr.io"
else
    info "To push ARM64 images you need to authenticate with ghcr.io."
    info "Create a Personal Access Token at: https://github.com/settings/tokens"
    info "Token needs: write:packages, read:packages"
    info ""
    info "Then run:"
    info "  echo \$GITHUB_TOKEN | docker login ghcr.io -u <your-github-username> --password-stdin"
fi

# ─────────────────────────────────────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════════"
echo " Docker + GPU setup complete"
echo "══════════════════════════════════════════════════════"
echo ""
echo " Builder:   $BUILDER_NAME (docker buildx use $BUILDER_NAME)"
echo " Platforms: linux/amd64, linux/arm64"
echo ""
echo " Build ARM64 image example:"
echo "   docker buildx build --platform linux/arm64 \\"
echo "     -t ghcr.io/ORG/isaac-robot-control:latest \\"
echo "     --push ."
echo ""
echo " Next: bash scripts/setup/setup-runner.sh"
echo ""
