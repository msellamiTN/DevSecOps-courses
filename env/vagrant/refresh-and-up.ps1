# Pull the latest repo state and bring the devsec VM up.
# Run from an elevated PowerShell (Hyper-V requires admin):
#   PS C:\DevSecOps-courses\env\vagrant> git pull ; .\refresh-and-up.ps1
Set-Location (Split-Path -Parent $PSScriptRoot -ErrorAction SilentlyContinue) 2>$null
Set-Location C:\DevSecOps-courses -ErrorAction SilentlyContinue
git pull
Set-Location env\vagrant
vagrant up devsec
vagrant ssh devsec -c "hostname; devsec-ip; ls ~/formation/scripts"
