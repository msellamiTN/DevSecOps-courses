# Data2AI Academy L00-01 — sanitized Windows 11 / WSL2 / Docker Desktop evidence capture
[CmdletBinding()]
param(
  [string]$OutputDirectory = (Join-Path $env:TEMP ("data2ai-l00-01-evidence-" + (Get-Date -Format "yyyyMMddTHHmmssZ")))
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$manifest = Join-Path $OutputDirectory "manifest.txt"
$preflight = Join-Path $OutputDirectory "preflight.txt"
$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add("captured_at_utc=$((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))")
$lines.Add("lab_id=L00-01")
$lines.Add("platform=Windows")
try {
  $os = Get-CimInstance Win32_OperatingSystem
  $cs = Get-CimInstance Win32_ComputerSystem
  $lines.Add("os_name=$($os.Caption)")
  $lines.Add("os_version=$($os.Version)")
  $lines.Add("os_build=$($os.BuildNumber)")
  $lines.Add("architecture=$($os.OSArchitecture)")
  $lines.Add("cpu_count=$((Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum)")
  $lines.Add("memory_total_bytes=$($cs.TotalPhysicalMemory)")
} catch { $lines.Add("os_inventory=unavailable") }
$git = Get-Command git -ErrorAction SilentlyContinue
if ($git) { $lines.Add("git_version=$(& git --version 2>&1)") } else { $lines.Add("git_version=unavailable") }
$docker = Get-Command docker -ErrorAction SilentlyContinue
if ($docker) {
  $lines.Add("docker_client=$(& docker --version 2>&1)")
  $lines.Add("docker_compose=$(& docker compose version 2>&1)")
  $server = & docker info --format 'version={{.ServerVersion}};os={{.OperatingSystem}};arch={{.Architecture}};cpus={{.NCPU}};memory_bytes={{.MemTotal}}' 2>&1
  $lines.Add("docker_server=$($server -join ' ')")
} else { $lines.Add("docker_client=unavailable"); $lines.Add("docker_server=unavailable") }
$wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
if ($wsl) {
  $lines.Add("[wsl_version]")
  $lines.Add((& wsl.exe --version 2>&1 | Out-String).Trim())
  $lines.Add("[wsl_status]")
  $lines.Add((& wsl.exe --status 2>&1 | Out-String).Trim())
  $lines.Add("[wsl_distros]")
  $lines.Add((& wsl.exe --list --verbose 2>&1 | Out-String).Trim())
} else { $lines.Add("wsl=unavailable") }
$lines | Set-Content -Encoding utf8 $manifest
$checks = [System.Collections.Generic.List[string]]::new()
$checks.Add("docker_cli_available=$([bool]$docker)")
$checks.Add("wsl_cli_available=$([bool]$wsl)")
if ($docker) {
  & docker info *> $null
  $checks.Add("docker_daemon_exit_code=$LASTEXITCODE")
} else { $checks.Add("docker_daemon_exit_code=not-run") }
$checks | Set-Content -Encoding utf8 $preflight
Get-FileHash -Algorithm SHA256 $manifest,$preflight | ForEach-Object { "$($_.Hash.ToLower())  $([IO.Path]::GetFileName($_.Path))" } | Set-Content -Encoding ascii (Join-Path $OutputDirectory "SHA256SUMS")
Write-Output "EVIDENCE_DIR=$OutputDirectory"
Write-Output "Manifest and preflight evidence captured. Review for sensitive host metadata before sharing."
