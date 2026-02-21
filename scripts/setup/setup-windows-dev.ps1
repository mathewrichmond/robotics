# setup-windows-dev.ps1
# Windows host setup for robotics dev machine
# Run as Administrator in PowerShell
#
# What this does:
#   1. Validates prerequisites (Docker Desktop, WSL2, NVIDIA drivers)
#   2. Reclaims old Linux HDD as D: (project storage)
#   3. Creates project directory structure on D:
#   4. Moves Docker Desktop data root to D:
#   5. Installs usbipd-win for Jetson USB flashing
#   6. Registers WSL2 autostart on boot for GitHub Actions runner
#
# Usage:
#   # Dry run (check only, no changes):
#   .\scripts\setup\setup-windows-dev.ps1 -DryRun
#
#   # Full setup:
#   .\scripts\setup\setup-windows-dev.ps1
#
#   # Skip disk reclaim (already done):
#   .\scripts\setup\setup-windows-dev.ps1 -SkipDiskSetup

param(
    [switch]$DryRun,
    [switch]$SkipDiskSetup,
    [switch]$SkipDockerConfig,
    [switch]$SkipUsbipdInstall,
    [switch]$SkipRunnerAutostart,
    [string]$StorageDriveLetter = "D",
    [int]$LinuxDiskNumber = 0
)

$ErrorActionPreference = "Stop"
$StorageDrive = "${StorageDriveLetter}:"

function Write-Step { param([string]$Msg) Write-Host "`n==> $Msg" -ForegroundColor Cyan }
function Write-OK   { param([string]$Msg) Write-Host "    [OK] $Msg" -ForegroundColor Green }
function Write-Warn { param([string]$Msg) Write-Host "    [WARN] $Msg" -ForegroundColor Yellow }
function Write-Fail { param([string]$Msg) Write-Host "    [FAIL] $Msg" -ForegroundColor Red }
function Write-Info { param([string]$Msg) Write-Host "    $Msg" -ForegroundColor Gray }

# ─────────────────────────────────────────────────────────────────────────────
# Admin check
# ─────────────────────────────────────────────────────────────────────────────
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Fail "This script must be run as Administrator."
    exit 1
}

if ($DryRun) { Write-Host "`n[DRY RUN MODE - no changes will be made]`n" -ForegroundColor Magenta }

# ─────────────────────────────────────────────────────────────────────────────
# 1. Validate Prerequisites
# ─────────────────────────────────────────────────────────────────────────────
Write-Step "Checking prerequisites"

# WSL2
$wslStatus = wsl --status 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-OK "WSL2 is installed"
} else {
    Write-Warn "WSL2 not detected. Install with: wsl --install"
}

# Docker Desktop
$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
if ($dockerCmd) {
    $dockerVersion = docker version --format "{{.Server.Version}}" 2>&1
    Write-OK "Docker Desktop found: $dockerVersion"
} else {
    Write-Warn "Docker not found. Install Docker Desktop from https://www.docker.com/products/docker-desktop/"
}

# NVIDIA GPU
$nvidiaSmi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidiaSmi) {
    $gpuName = (nvidia-smi --query-gpu=name --format=csv,noheader 2>&1).Trim()
    Write-OK "NVIDIA GPU: $gpuName"
} else {
    Write-Warn "nvidia-smi not found. Install NVIDIA drivers."
}

# winget
$wingetCmd = Get-Command winget -ErrorAction SilentlyContinue
if ($wingetCmd) {
    Write-OK "winget available"
} else {
    Write-Warn "winget not found. Install via Microsoft Store (App Installer)."
}

# ─────────────────────────────────────────────────────────────────────────────
# 2. Reclaim Linux HDD
# ─────────────────────────────────────────────────────────────────────────────
if (-not $SkipDiskSetup) {
    Write-Step "Reclaiming Linux HDD (Disk $LinuxDiskNumber → $StorageDrive)"

    $disk = Get-Disk -Number $LinuxDiskNumber -ErrorAction SilentlyContinue
    if (-not $disk) {
        Write-Fail "Disk $LinuxDiskNumber not found."
        exit 1
    }

    Write-Info "Disk: $($disk.FriendlyName) | $([math]::Round($disk.Size/1TB, 2)) TB | $($disk.PartitionStyle)"

    # Check if drive letter already assigned
    $existingPartition = Get-Partition -DiskNumber $LinuxDiskNumber -ErrorAction SilentlyContinue |
        Where-Object { $_.DriveLetter -eq $StorageDriveLetter }
    if ($existingPartition) {
        Write-OK "$StorageDrive already exists (Partition $($existingPartition.PartitionNumber)). Skipping disk wipe."
    } else {
        # Show current partitions for confirmation
        $partitions = Get-Partition -DiskNumber $LinuxDiskNumber -ErrorAction SilentlyContinue
        Write-Info "Current partitions:"
        $partitions | ForEach-Object {
            Write-Info "  Part $($_.PartitionNumber): $([math]::Round($_.Size/1GB,1)) GB  Type=$($_.Type)"
        }

        Write-Host ""
        Write-Host "  WARNING: ALL DATA on Disk $LinuxDiskNumber will be PERMANENTLY DESTROYED." -ForegroundColor Red
        Write-Host "  This includes the old Linux install. Make sure this is the correct disk." -ForegroundColor Red
        Write-Host ""

        if (-not $DryRun) {
            $confirm = Read-Host "  Type 'yes' to proceed with disk wipe"
            if ($confirm -ne "yes") {
                Write-Warn "Disk wipe cancelled."
            } else {
                Write-Info "Clearing disk and creating new NTFS volume..."

                # Clear disk (removes all partitions)
                Clear-Disk -Number $LinuxDiskNumber -RemoveData -RemoveOEM -Confirm:$false

                # Initialize as GPT
                Initialize-Disk -Number $LinuxDiskNumber -PartitionStyle GPT

                # Create full-size NTFS partition
                $newPartition = New-Partition -DiskNumber $LinuxDiskNumber -UseMaximumSize -DriveLetter $StorageDriveLetter
                Format-Volume -DriveLetter $StorageDriveLetter -FileSystem NTFS -NewFileSystemLabel "RoboticsData" -Confirm:$false

                Write-OK "Disk $LinuxDiskNumber formatted as NTFS → $StorageDrive"
            }
        } else {
            Write-Info "[DRY RUN] Would wipe Disk $LinuxDiskNumber and create $StorageDrive (NTFS)"
        }
    }

    # Create project directory structure
    Write-Step "Creating project directory structure on $StorageDrive"
    $dirs = @(
        "$StorageDrive\data",
        "$StorageDrive\data\config",
        "$StorageDrive\data\worldgraph",
        "$StorageDrive\data\sessions",
        "$StorageDrive\models",
        "$StorageDrive\logs",
        "$StorageDrive\docker-data"
    )
    foreach ($dir in $dirs) {
        if (-not $DryRun) {
            New-Item -ItemType Directory -Force -Path $dir | Out-Null
            Write-OK "Created $dir"
        } else {
            Write-Info "[DRY RUN] Would create $dir"
        }
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Configure Docker Desktop data root
# ─────────────────────────────────────────────────────────────────────────────
if (-not $SkipDockerConfig) {
    Write-Step "Configuring Docker Desktop data root → $StorageDrive\docker-data"

    $dockerConfigDir = "$env:APPDATA\Docker"
    $dockerConfigFile = "$dockerConfigDir\settings.json"

    if (Test-Path $dockerConfigFile) {
        $dockerConfig = Get-Content $dockerConfigFile | ConvertFrom-Json
        $currentRoot = $dockerConfig.'data-root'
        Write-Info "Current Docker data-root: $currentRoot"

        if ($currentRoot -ne "$StorageDrive\docker-data") {
            if (-not $DryRun) {
                # Backup existing config
                Copy-Item $dockerConfigFile "$dockerConfigFile.bak"
                $dockerConfig.'data-root' = "$StorageDrive\docker-data"
                $dockerConfig | ConvertTo-Json -Depth 10 | Set-Content $dockerConfigFile
                Write-OK "Updated Docker data-root to $StorageDrive\docker-data"
                Write-Warn "Restart Docker Desktop for changes to take effect"
            } else {
                Write-Info "[DRY RUN] Would update Docker data-root to $StorageDrive\docker-data"
            }
        } else {
            Write-OK "Docker data-root already set to $StorageDrive\docker-data"
        }
    } else {
        Write-Warn "Docker Desktop settings.json not found at $dockerConfigFile"
        Write-Info "Set 'data-root' manually in Docker Desktop → Settings → Resources → Advanced"
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# 4. Install usbipd-win (for Jetson USB passthrough to WSL2)
# ─────────────────────────────────────────────────────────────────────────────
if (-not $SkipUsbipdInstall) {
    Write-Step "Installing usbipd-win (USB → WSL2 passthrough for Jetson flashing)"

    $usbipd = Get-Command usbipd -ErrorAction SilentlyContinue
    if ($usbipd) {
        $usbipdVer = usbipd --version 2>&1
        Write-OK "usbipd-win already installed: $usbipdVer"
    } else {
        if (-not $DryRun) {
            if ($wingetCmd) {
                Write-Info "Installing usbipd-win via winget..."
                winget install --id dorssel.usbipd-win --accept-package-agreements --accept-source-agreements
                Write-OK "usbipd-win installed"
            } else {
                Write-Warn "winget not available. Install usbipd-win manually from:"
                Write-Info "  https://github.com/dorssel/usbipd-win/releases"
            }
        } else {
            Write-Info "[DRY RUN] Would install usbipd-win via winget"
        }
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# 5. Register WSL2 autostart on Windows boot (for GitHub Actions runner)
# ─────────────────────────────────────────────────────────────────────────────
if (-not $SkipRunnerAutostart) {
    Write-Step "Registering WSL2 autostart scheduled task (GitHub Actions runner)"

    $taskName = "WSL2-GitHubRunner-Autostart"
    $existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

    if ($existingTask) {
        Write-OK "Scheduled task '$taskName' already exists"
    } else {
        if (-not $DryRun) {
            $action = New-ScheduledTaskAction `
                -Execute "wsl.exe" `
                -Argument "-d Ubuntu -- bash -c `"sudo systemctl start actions.runner.* 2>/dev/null; sudo systemctl start docker 2>/dev/null`""

            $trigger = New-ScheduledTaskTrigger -AtStartup

            $principal = New-ScheduledTaskPrincipal `
                -UserId "SYSTEM" `
                -LogonType ServiceAccount `
                -RunLevel Highest

            $settings = New-ScheduledTaskSettingsSet `
                -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
                -RestartCount 3 `
                -RestartInterval (New-TimeSpan -Minutes 1)

            Register-ScheduledTask `
                -TaskName $taskName `
                -Action $action `
                -Trigger $trigger `
                -Principal $principal `
                -Settings $settings `
                -Description "Starts WSL2 Ubuntu and GitHub Actions runner on Windows boot"

            Write-OK "Scheduled task '$taskName' registered"
        } else {
            Write-Info "[DRY RUN] Would register scheduled task '$taskName' for WSL2 autostart"
        }
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host " Setup Complete" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host " Next steps:" -ForegroundColor White
Write-Host "   1. Restart Docker Desktop (if data-root was changed)" -ForegroundColor Gray
Write-Host "   2. Open WSL2 and run: bash scripts/setup/setup-wsl2-docker.sh" -ForegroundColor Gray
Write-Host "   3. Register GitHub Actions runner: bash scripts/setup/setup-runner.sh" -ForegroundColor Gray
Write-Host "   4. To flash Jetson: bash scripts/setup/flash-jetson.sh" -ForegroundColor Gray
Write-Host ""
