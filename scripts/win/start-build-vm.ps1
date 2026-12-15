<#
.SYNOPSIS
    Launch the BHARAT OS Debian 13 build VM using QEMU + WHPX on Drive D:.
.DESCRIPTION
    Safe resource defaults for 16 GB RAM / 4-core host:
      - 4096 MB RAM (override with -MemoryMB 6144 when needed)
      - 3 vCPUs (leaves 1 core for Windows host)
      - 40 GB dynamic qcow2 disk on D:\BharatOS-VM\disks\bharat-build.qcow2
      - SSH port forwarding: localhost:2222 -> VM:22
#>
param(
    [int]$MemoryMB = 4096,
    [int]$CpuCores = 3,
    [string]$InstallIso = "",
    [switch]$Headless
)

$ErrorActionPreference = "Stop"

$QemuExe   = "D:\Tools\QEMU\qemu-system-x86_64.exe"
$OvmfCode  = "D:\Tools\QEMU\share\edk2-x86_64-code.fd"
$OvmfVarsTemplate = "D:\Tools\QEMU\share\edk2-i386-vars.fd"
$VmDisk    = "D:\BharatOS-VM\disks\bharat-build.qcow2"
$VmVars    = "D:\BharatOS-VM\config\bharat-build-vars.fd"

if (-not (Test-Path $QemuExe))  { throw "QEMU not found at $QemuExe" }
if (-not (Test-Path $VmDisk))   { throw "Build VM disk not found at $VmDisk" }
if (-not (Test-Path $OvmfCode)) { throw "UEFI firmware not found at $OvmfCode" }

if (-not (Test-Path $VmVars)) {
    if (-not (Test-Path $OvmfVarsTemplate)) { throw "UEFI vars template not found at $OvmfVarsTemplate" }
    Copy-Item -Path $OvmfVarsTemplate -Destination $VmVars
}

$qemuArgs = @(
    "-name", "BharatOS-Debian13-Build",
    "-machine", "q35,accel=whpx",
    "-cpu", "host",
    "-smp", "$CpuCores",
    "-m", "$MemoryMB",
    "-drive", "if=pflash,format=raw,readonly=on,file=$OvmfCode",
    "-drive", "if=pflash,format=raw,file=$VmVars",
    "-drive", "file=$VmDisk,if=virtio,format=qcow2",
    "-netdev", "user,id=net0,hostfwd=tcp::2222-:22",
    "-device", "virtio-net-pci,netdev=net0",
    "-device", "virtio-rng-pci"
)

if ($InstallIso -ne "") {
    if (-not (Test-Path $InstallIso)) { throw "Installer ISO not found: $InstallIso" }
    $qemuArgs += @("-cdrom", $InstallIso, "-boot", "order=dc")
}

if ($Headless) {
    $qemuArgs += @("-display", "none", "-serial", "mon:stdio")
} else {
    $qemuArgs += @("-vga", "std", "-display", "gtk", "-device", "qemu-xhci", "-device", "usb-tablet")
}

Write-Host "Starting BHARAT OS Debian 13 Build VM ($MemoryMB MB RAM, $CpuCores vCPUs, WHPX)..."
Write-Host "SSH forward: ssh -p 2222 bharatdev@localhost"
& $QemuExe @qemuArgs
