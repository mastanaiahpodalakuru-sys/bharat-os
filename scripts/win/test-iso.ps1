<#
.SYNOPSIS
    Boot a built BHARAT OS .iso safely inside an isolated QEMU VM on Drive D:.
.DESCRIPTION
    Never touches Windows host disks. Supports UEFI (default) or legacy BIOS testing.
#>
param(
    [Parameter(Mandatory=$true)]
    [string]$IsoPath,
    [ValidateSet("uefi","bios")]
    [string]$BootMode = "uefi",
    [int]$MemoryMB = 4096,
    [int]$CpuCores = 3,
    [switch]$WithTestDisk
)

$ErrorActionPreference = "Stop"

$QemuExe  = "D:\Tools\QEMU\qemu-system-x86_64.exe"
$QemuImg  = "D:\Tools\QEMU\qemu-img.exe"
$OvmfCode = "D:\Tools\QEMU\share\edk2-x86_64-code.fd"
$TestDisk = "D:\BharatOS-VM\disks\bharat-test-scratch.qcow2"

if (-not (Test-Path $QemuExe)) { throw "QEMU not found at $QemuExe" }
if (-not (Test-Path $IsoPath)) { throw "ISO not found: $IsoPath" }

$qemuArgs = @(
    "-name", "BharatOS-ISO-Test",
    "-machine", "q35,accel=whpx",
    "-cpu", "host",
    "-smp", "$CpuCores",
    "-m", "$MemoryMB",
    "-cdrom", $IsoPath,
    "-boot", "d",
    "-vga", "virtio",
    "-display", "gtk",
    "-device", "qemu-xhci",
    "-device", "usb-tablet",
    "-device", "intel-hda",
    "-device", "hda-duplex",
    "-netdev", "user,id=net0",
    "-device", "virtio-net-pci,netdev=net0",
    "-device", "virtio-rng-pci"
)

if ($BootMode -eq "uefi") {
    $qemuArgs += @("-bios", $OvmfCode)
}

if ($WithTestDisk) {
    if (-not (Test-Path $TestDisk)) {
        & $QemuImg create -f qcow2 $TestDisk 30G
    }
    $qemuArgs += @("-drive", "file=$TestDisk,if=virtio,format=qcow2")
}

Write-Host "Booting ISO ($BootMode mode, $MemoryMB MB RAM, $CpuCores vCPUs): $IsoPath"
& $QemuExe @qemuArgs
