# resize-pipeline-disk.ps1 - grow the mylab-pipeline VHDX (box ships ~20G max,
# the full DevSecOps chain needs ~40G). Run in an ADMINISTRATOR PowerShell
# after `vagrant up pipeline --no-provision`, before `vagrant provision pipeline`.
#
#   .\resize-pipeline-disk.ps1            # 60 GB target (default)
#   .\resize-pipeline-disk.ps1 -SizeGB 80
#
# Requires elevation (Hyper-V). Idempotent: skips when already large enough.
param(
    [int]$SizeGB = 60,
    [string]$VmName = "mylab-pipeline"
)
$ErrorActionPreference = "Stop"

$vm = Get-VM -Name $VmName -ErrorAction SilentlyContinue
if (-not $vm) { throw "VM '$VmName' not found - run: vagrant up pipeline --no-provision" }

$vhd = Get-VMHardDiskDrive -VMName $VmName | Select-Object -First 1
if (-not $vhd) { throw "no hard disk on '$VmName'" }
$path = $vhd.Path
$current = (Get-VHD -Path $path).Size / 1GB
Write-Host ("current vhdx max: {0:N1} GB - target: {1} GB" -f $current, $SizeGB)

if ($current -ge $SizeGB) {
    Write-Host "already large enough - nothing to do"
    exit 0
}

$wasRunning = ($vm.State -eq 'Running')
if ($wasRunning) {
    Write-Host "stopping VM for offline resize..."
    Stop-VM -Name $VmName -Force
}

Resize-VHD -Path $path -SizeBytes ($SizeGB * 1GB)
Write-Host "-> vhdx resized to $SizeGB GB"

if ($wasRunning) {
    Start-VM -Name $VmName
    Write-Host "-> VM restarted - guest partition growth happens in 05-growdisk.sh during vagrant provision"
}
Write-Host "next: vagrant provision pipeline"
