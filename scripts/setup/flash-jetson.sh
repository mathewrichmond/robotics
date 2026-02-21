#!/usr/bin/env bash
# flash-jetson.sh
# Flash a Jetson Orin Nano from WSL2 using NVIDIA SDK Manager (Docker image).
# USB is passed through from Windows to WSL2 via usbipd-win.
#
# Prerequisites (Windows side, run once):
#   1. Install usbipd-win:  winget install dorssel.usbipd-win
#   2. Bind the Jetson USB: usbipd bind --busid <busid>
#      (find busid with: usbipd list)
#
# Prerequisites (WSL2 side):
#   - Docker running (Docker Desktop WSL2 integration)
#   - nvcr.io login: docker login nvcr.io
#     (get API key from https://ngc.nvidia.com/setup/api-key)
#
# Usage:
#   # Step 1 (Windows PowerShell, run as Admin):
#   #   usbipd list                        # find Jetson busid (NVIDIA Corp. APX)
#   #   usbipd bind --busid 1-3            # bind it (one-time)
#   #   usbipd attach --wsl --busid 1-3   # attach before running this script
#
#   # Step 2 (WSL2):
#   bash scripts/setup/flash-jetson.sh
#
#   # Non-interactive with USB busid hint:
#   USBIPD_BUSID=1-3 bash scripts/setup/flash-jetson.sh

set -euo pipefail

SDKM_IMAGE="nvcr.io/nvidia/nxp/sdkmanager:latest"
JETPACK_VERSION="6.1"   # Change to desired JetPack version

step()  { echo -e "\n\033[36m==> $*\033[0m"; }
ok()    { echo -e "    \033[32m[OK]\033[0m $*"; }
warn()  { echo -e "    \033[33m[WARN]\033[0m $*"; }
info()  { echo -e "    \033[90m$*\033[0m"; }
fail()  { echo -e "    \033[31m[FAIL]\033[0m $*"; exit 1; }

# ─────────────────────────────────────────────────────────────────────────────
# 1. Check USB passthrough
# ─────────────────────────────────────────────────────────────────────────────
step "Checking Jetson USB connection"

# Look for NVIDIA APX device (Jetson in recovery mode)
if lsusb 2>/dev/null | grep -qi "NVIDIA Corp. APX"; then
    ok "Jetson detected in recovery mode (NVIDIA Corp. APX)"
elif lsusb 2>/dev/null | grep -qi "0955:7323\|0955:7420\|0955:7045"; then
    ok "Jetson USB device detected"
else
    warn "Jetson not detected on USB."
    echo ""
    echo "  To attach the Jetson USB from Windows (run in PowerShell as Admin):"
    echo ""
    echo "    usbipd list"
    echo "    usbipd bind --busid <busid>       # one-time setup"
    echo "    usbipd attach --wsl --busid <busid>"
    echo ""
    echo "  Then put Jetson in Force Recovery Mode:"
    echo "    - Power off the Jetson"
    echo "    - Hold the REC (Force Recovery) button"
    echo "    - While holding REC, press and release POWER"
    echo "    - Release REC after 2 seconds"
    echo "    - Connect USB-C to the Windows machine"
    echo ""

    if [[ -n "${USBIPD_BUSID:-}" ]]; then
        warn "usbipd attach must be run from Windows PowerShell (Admin), not WSL2."
        warn "Run: usbipd attach --wsl --busid ${USBIPD_BUSID}"
    fi

    read -rp "  Continue anyway? (y/N) " ans
    [[ "${ans,,}" == "y" ]] || exit 0
fi

# ─────────────────────────────────────────────────────────────────────────────
# 2. Check Docker and SDK Manager image
# ─────────────────────────────────────────────────────────────────────────────
step "Checking SDK Manager Docker image"

if ! docker info &>/dev/null; then
    fail "Docker is not running. Start Docker Desktop on Windows."
fi

if docker image inspect "${SDKM_IMAGE}" &>/dev/null; then
    ok "SDK Manager image already pulled"
else
    info "Pulling SDK Manager image (this is large, ~2GB)..."
    info "You need an NGC API key from: https://ngc.nvidia.com/setup/api-key"
    info ""
    info "Login first if needed:"
    info "  docker login nvcr.io -u '\$oauthtoken' --password <NGC_API_KEY>"
    echo ""
    docker pull "${SDKM_IMAGE}"
    ok "SDK Manager image pulled"
fi

# ─────────────────────────────────────────────────────────────────────────────
# 3. Launch SDK Manager
# ─────────────────────────────────────────────────────────────────────────────
step "Launching NVIDIA SDK Manager"

info "JetPack version: ${JETPACK_VERSION}"
info "Target: Jetson Orin Nano"
info ""
info "SDK Manager will open a web UI at http://localhost:8888"
info "Or use the CLI flags below for headless operation."
info ""

# Expose USB devices to the container and forward X11 if available
DISPLAY_FLAG=""
if [[ -n "${DISPLAY:-}" ]]; then
    DISPLAY_FLAG="-e DISPLAY=${DISPLAY} -v /tmp/.X11-unix:/tmp/.X11-unix"
fi

docker run --rm -it \
    --privileged \
    --network host \
    ${DISPLAY_FLAG} \
    -v /dev/bus/usb:/dev/bus/usb \
    -v "${HOME}/.nvsdkm:/root/.nvsdkm" \
    -v "${HOME}/nvidia:/root/nvidia" \
    "${SDKM_IMAGE}" \
    --cli install \
    --logintype devzone \
    --product Jetson \
    --version "${JETPACK_VERSION}" \
    --targetos Linux \
    --host \
    --target P3767-0005 \
    --flash all \
    --additionalsdk "DeepStream 7.0" || {
        warn "SDK Manager exited. This is normal if you used the GUI."
        warn "Check the SDK Manager web UI at http://localhost:8888 if it was running."
    }

echo ""
echo "══════════════════════════════════════════════════════"
echo " Flash complete"
echo "══════════════════════════════════════════════════════"
echo ""
echo " Next steps:"
echo "   1. Wait for Jetson to reboot and complete first-boot setup"
echo "   2. Find Jetson IP: nmap -sn 192.168.1.0/24 | grep -A2 NVIDIA"
echo "   3. Run first-boot config (from jetson-orin-nano repo):"
echo "      bash scripts/system/setup-jetson-firstboot.sh <jetson-ip>"
echo ""
