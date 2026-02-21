#!/usr/bin/env bash
# setup-wsl2-docker.sh
# Run inside WSL2 Ubuntu to configure Docker CE + NVIDIA Container Toolkit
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
# 1. Install Docker CE (if not already installed)
# ─────────────────────────────────────────────────────────────────────────────
step "Checking / Installing Docker CE"

if docker info &>/dev/null; then
    DOCKER_VER=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "unknown")
    ok "Docker CE already running (server $DOCKER_VER)"
else
    info "Installing Docker CE..."
    run "sudo apt-get update -qq"
    run "sudo apt-get install -y ca-certificates curl gnupg"
    run "sudo install -m 0755 -d /etc/apt/keyrings"
    run "curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg"
    run "sudo chmod a+r /etc/apt/keyrings/docker.gpg"
    run "echo \"deb [arch=\$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \$(lsb_release -cs) stable\" | sudo tee /etc/apt/sources.list.d/docker.list"
    run "sudo apt-get update -qq"
    run "sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin"
    run "sudo usermod -aG docker \$USER"

    # Enable systemd if not already (WSL2 Ubuntu 22.04+)
    if ! grep -q 'systemd=true' /etc/wsl.conf 2>/dev/null; then
        info "Enabling systemd in /etc/wsl.conf..."
        run "echo -e '[boot]\nsystemd=true' | sudo tee -a /etc/wsl.conf"
        warn "WSL restart required: run 'wsl --shutdown' from PowerShell, then reopen Ubuntu."
    fi

    run "sudo systemctl enable docker"
    run "sudo systemctl start docker"
    ok "Docker CE installed and started"
fi

# ─────────────────────────────────────────────────────────────────────────────
# 2. NVIDIA Container Toolkit
# ─────────────────────────────────────────────────────────────────────────────
step "NVIDIA Container Toolkit"

if nvidia-smi &>/dev/null; then
    ok "nvidia-smi: $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
else
    warn "nvidia-smi not accessible — check Windows NVIDIA drivers and WSL2 GPU support."
    info "See: https://docs.nvidia.com/cuda/wsl-user-guide/"
fi

if dpkg -l | grep -q nvidia-container-toolkit 2>/dev/null; then
    ok "NVIDIA Container Toolkit already installed"
else
    info "Installing nvidia-container-toolkit..."
    run "curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg"
    run "curl -sL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
        | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
        | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list"
    run "sudo apt-get update -qq"
    run "sudo apt-get install -y nvidia-container-toolkit"
    ok "NVIDIA Container Toolkit installed"
fi

# Configure Docker runtime and restart
run "sudo nvidia-ctk runtime configure --runtime=docker"
run "sudo systemctl restart docker"
ok "Docker NVIDIA runtime configured"

# Validate GPU in container
step "Validating GPU access in Docker"
if $DRY_RUN; then
    info "[DRY RUN] Would run: docker run --rm --gpus all nvidia/cuda:12.2-base-ubuntu22.04 nvidia-smi"
else
    if docker run --rm --gpus all nvidia/cuda:12.2-base-ubuntu22.04 nvidia-smi &>/dev/null; then
        ok "GPU accessible inside Docker containers"
    else
        warn "GPU not accessible in Docker. Try: sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker"
    fi
fi

# ─────────────────────────────────────────────────────────────────────────────
# 3. Docker buildx for ARM64 (Jetson cross-compilation)
# ─────────────────────────────────────────────────────────────────────────────
step "Setting up Docker buildx for ARM64 cross-compilation"

if $DRY_RUN; then
    info "[DRY RUN] Would install QEMU binfmt and create robotics-builder"
else
    docker run --privileged --rm tonistiigi/binfmt --install all
    ok "QEMU binfmt handlers installed"
fi

BUILDER_NAME="robotics-builder"
if docker buildx ls 2>/dev/null | grep -q "$BUILDER_NAME"; then
    ok "buildx builder '$BUILDER_NAME' already exists"
    run "docker buildx use $BUILDER_NAME"
else
    run "docker buildx create --name $BUILDER_NAME --driver docker-container --use"
    run "docker buildx inspect --bootstrap"
    ok "buildx builder '$BUILDER_NAME' created and bootstrapped"
fi

if ! $DRY_RUN; then
    PLATFORMS=$(docker buildx inspect --bootstrap 2>/dev/null | grep Platforms | head -1 || echo "")
    if echo "$PLATFORMS" | grep -q "linux/arm64"; then
        ok "linux/arm64 available: $PLATFORMS"
    else
        warn "linux/arm64 not listed: $PLATFORMS"
    fi
fi

# ─────────────────────────────────────────────────────────────────────────────
# 4. ghcr.io login
# ─────────────────────────────────────────────────────────────────────────────
step "GitHub Container Registry (ghcr.io) login"

if docker system info 2>/dev/null | grep -q "ghcr.io"; then
    ok "Already logged into ghcr.io"
else
    info "To push ARM64 images authenticate with ghcr.io:"
    info "  Create a PAT at: https://github.com/settings/tokens (write:packages, read:packages)"
    info "  echo \$GITHUB_TOKEN | docker login ghcr.io -u <your-github-username> --password-stdin"
fi

# ─────────────────────────────────────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════════"
echo " Docker CE + GPU setup complete"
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
