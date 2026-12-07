# Synchronize devsec.mylab -> current DHCP IP of the devsec VM.
# Runs automatically after `vagrant up|reload|resume` (Vagrantfile trigger); also safe to run by hand.
# Requires elevated PowerShell (Hyper-V + hosts file write).
# NOTE: ASCII only -- PowerShell 5.1 reads .ps1 files as cp1252 without a BOM;
#       a UTF-8 em-dash decodes to a stray smart-quote and breaks parsing.
$ErrorActionPreference = 'SilentlyContinue'
$vm = 'mylab-devsec'
Set-Location (Split-Path -Parent $PSScriptRoot)   # env\vagrant -- `vagrant ssh` needs the Vagrantfile dir

$ip = (Get-VMNetworkAdapter -VMName $vm | Select-Object -ExpandProperty IPAddresses |
       Where-Object { $_ -match '^\d{1,3}(\.\d{1,3}){3}$' } | Select-Object -First 1)
if (-not $ip) { Write-Host "No DHCP address yet for $vm -- retry in a few seconds." ; exit 0 }

# 1) inside the guest
& vagrant ssh devsec -c "sudo /usr/local/sbin/devsec-hosts" 2>$null | Out-Host

# 2) Windows hosts file
$hostsFile = "$env:SystemRoot\System32\drivers\etc\hosts"
$lines = Get-Content $hostsFile | Where-Object { $_ -notmatch 'devsec\.mylab' }
$lines += "$ip devsec.mylab"
$lines | Set-Content $hostsFile -Encoding ASCII
Write-Host "devsec.mylab -> $ip (guest + Windows hosts updated)"
