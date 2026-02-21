#!/usr/bin/env bash
# setup-runner.sh
# Installs and registers a GitHub Actions self-hosted runner inside WSL2 Ubuntu.
# The runner is registered at the GitHub account level so it serves all repos.
#
# Prerequisites:
#   - WSL2 Ubuntu running with Docker accessible
#   - GitHub Personal Access Token with manage_runners:org scope (or repo scope)
#     Create at: https://github.com/settings/tokens → Fine-grained → Runner management
#
# Usage:
#   # Interactive (prompts for token + GitHub username):
#   bash scripts/setup/setup-runner.sh
#
#   # Non-interactive (org/user level):
#   GITHUB_OWNER=<username-or-org> GITHUB_TOKEN=<pat> bash scripts/setup/setup-runner.sh
#
#   # Repo level (no PAT needed - paste token from GitHub UI directly):
#   GITHUB_OWNER=<username> GITHUB_REPO=<repo> GITHUB_TOKEN=<pat> bash scripts/setup/setup-runner.sh

set -euo pipefail

RUNNER_VERSION="2.322.0"  # Check latest: https://github.com/actions/runner/releases
RUNNER_DIR="${HOME}/actions-runner"
RUNNER_LABELS="self-hosted,linux,x64,gpu,docker"

step()  { echo -e "\n\033[36m==> $*\033[0m"; }
ok()    { echo -e "    \033[32m[OK]\033[0m $*"; }
warn()  { echo -e "    \033[33m[WARN]\033[0m $*"; }
info()  { echo -e "    \033[90m$*\033[0m"; }
fail()  { echo -e "    \033[31m[FAIL]\033[0m $*"; exit 1; }

# ─────────────────────────────────────────────────────────────────────────────
# 0. Collect inputs
# ─────────────────────────────────────────────────────────────────────────────
if [[ -z "${GITHUB_OWNER:-}" ]]; then
    read -rp "GitHub username or org name: " GITHUB_OWNER
fi

if [[ -z "${GITHUB_TOKEN:-}" ]]; then
    read -rsp "GitHub Personal Access Token (or paste registration token directly if GITHUB_REPO set): " GITHUB_TOKEN
    echo ""
fi

# ─────────────────────────────────────────────────────────────────────────────
# 1. Fetch runner registration token from GitHub API
# ─────────────────────────────────────────────────────────────────────────────
step "Fetching runner registration token from GitHub API"

# If a specific repo is set, register at repo level
if [[ -n "${GITHUB_REPO:-}" ]]; then
    info "Registering at repo level: ${GITHUB_OWNER}/${GITHUB_REPO}"
    REG_TOKEN=$(curl -s -X POST \
        -H "Authorization: Bearer ${GITHUB_TOKEN}" \
        -H "Accept: application/vnd.github+json" \
        -H "X-GitHub-Api-Version: 2022-11-28" \
        "https://api.github.com/repos/${GITHUB_OWNER}/${GITHUB_REPO}/actions/runners/registration-token" \
        2>/dev/null | grep -o '"token":"[^"]*"' | cut -d'"' -f4 || true)
    RUNNER_URL="https://github.com/${GITHUB_OWNER}/${GITHUB_REPO}"
else
    # Try org-level first, fall back to user-level
    REG_TOKEN=$(curl -s -X POST \
        -H "Authorization: Bearer ${GITHUB_TOKEN}" \
        -H "Accept: application/vnd.github+json" \
        -H "X-GitHub-Api-Version: 2022-11-28" \
        "https://api.github.com/orgs/${GITHUB_OWNER}/actions/runners/registration-token" \
        2>/dev/null | grep -o '"token":"[^"]*"' | cut -d'"' -f4 || true)

    if [[ -z "${REG_TOKEN}" ]]; then
        REG_TOKEN=$(curl -s -X POST \
            -H "Authorization: Bearer ${GITHUB_TOKEN}" \
            -H "Accept: application/vnd.github+json" \
            -H "X-GitHub-Api-Version: 2022-11-28" \
            "https://api.github.com/user/actions/runners/registration-token" \
            2>/dev/null | grep -o '"token":"[^"]*"' | cut -d'"' -f4 || true)
        info "Using user-level runner"
    else
        info "Using org-level runner"
    fi
    RUNNER_URL="https://github.com/${GITHUB_OWNER}"
fi

if [[ -z "${REG_TOKEN}" ]]; then
    fail "Could not fetch registration token. Check your PAT has 'repo' scope (Settings → Developer settings → Personal access tokens)."
fi
ok "Registration token obtained"

# ─────────────────────────────────────────────────────────────────────────────
# 2. Download runner binary
# ─────────────────────────────────────────────────────────────────────────────
step "Installing GitHub Actions runner v${RUNNER_VERSION}"

if [[ -f "${RUNNER_DIR}/run.sh" ]]; then
    ok "Runner already installed at ${RUNNER_DIR}"
else
    RUNNER_ARCHIVE="actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"
    RUNNER_URL_DL="https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/${RUNNER_ARCHIVE}"

    mkdir -p "${RUNNER_DIR}"
    info "Downloading ${RUNNER_ARCHIVE}..."
    curl -fsSL -o "/tmp/${RUNNER_ARCHIVE}" "${RUNNER_URL_DL}"

    info "Extracting to ${RUNNER_DIR}..."
    tar xzf "/tmp/${RUNNER_ARCHIVE}" -C "${RUNNER_DIR}"
    rm "/tmp/${RUNNER_ARCHIVE}"

    ok "Runner binary extracted to ${RUNNER_DIR}"
fi

# ─────────────────────────────────────────────────────────────────────────────
# 3. Configure runner
# ─────────────────────────────────────────────────────────────────────────────
step "Configuring runner"

if [[ -f "${RUNNER_DIR}/.runner" ]]; then
    ok "Runner already configured (${RUNNER_DIR}/.runner exists)"
    info "To reconfigure: rm ${RUNNER_DIR}/.runner && re-run this script"
else
    RUNNER_NAME="$(hostname)-wsl2"
    info "Runner name: ${RUNNER_NAME}"
    info "Labels:      ${RUNNER_LABELS}"
    info "URL:         ${RUNNER_URL}"

    cd "${RUNNER_DIR}"
    ./config.sh \
        --url "${RUNNER_URL}" \
        --token "${REG_TOKEN}" \
        --name "${RUNNER_NAME}" \
        --labels "${RUNNER_LABELS}" \
        --work "_work" \
        --unattended \
        --replace

    ok "Runner configured"
fi

# ─────────────────────────────────────────────────────────────────────────────
# 4. Install as systemd service
# ─────────────────────────────────────────────────────────────────────────────
step "Installing runner as systemd service"

# WSL2 may need systemd enabled in /etc/wsl.conf
if ! grep -q "systemd=true" /etc/wsl.conf 2>/dev/null; then
    warn "systemd may not be enabled in WSL2."
    info "Add to /etc/wsl.conf and restart WSL2:"
    info "  [boot]"
    info "  systemd=true"
    info ""
    info "Then re-run this script to install the service."
    info "Continuing anyway..."
fi

if systemctl --quiet is-active "actions.runner.*" 2>/dev/null; then
    ok "Runner service already active"
else
    cd "${RUNNER_DIR}"
    sudo ./svc.sh install
    sudo ./svc.sh start
    ok "Runner service installed and started"
fi

# Verify service status
SERVICE_NAME=$(sudo ./svc.sh status 2>/dev/null | grep -o 'actions\.runner\.[^ ]*' | head -1 || echo "actions.runner.*")
if systemctl --quiet is-active "${SERVICE_NAME}" 2>/dev/null; then
    ok "Service '${SERVICE_NAME}' is running"
else
    warn "Service may not be running. Check: sudo systemctl status ${SERVICE_NAME}"
fi

# ─────────────────────────────────────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════════"
echo " GitHub Actions runner setup complete"
echo "══════════════════════════════════════════════════════"
echo ""
echo " Runner dir:  ${RUNNER_DIR}"
echo " Labels:      ${RUNNER_LABELS}"
echo " URL:         ${RUNNER_URL}"
echo ""
echo " Service commands:"
echo "   sudo systemctl status  ${SERVICE_NAME:-actions.runner.*}"
echo "   sudo systemctl restart ${SERVICE_NAME:-actions.runner.*}"
echo "   sudo systemctl stop    ${SERVICE_NAME:-actions.runner.*}"
echo ""
echo " View runner in GitHub:"
echo "   https://github.com/${GITHUB_OWNER}/settings/actions/runners"
echo ""
echo " Workflows can now target this runner with:"
echo "   runs-on: [self-hosted, linux, gpu]"
echo ""
