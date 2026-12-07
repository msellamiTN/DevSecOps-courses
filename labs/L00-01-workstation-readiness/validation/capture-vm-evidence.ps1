# Data2AI Academy L00-01 — sanitized Windows 11 / WSL2 / Docker Desktop evidence capture
[CmdletBinding()]
param(
  [string]$OutputDirectory = (Join-Path $env:TEMP ("data2ai-l00-01-evidence-" + (Get-Date -Format "yyyyMMddTHHmmssZ")))
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$manifest = Join-Path $OutputDirectory "manifest.txt"
$preflight = Join-Path $OutputDirectory "preflight.txt"
$hashes = Join-Path $OutputDirectory "SHA256SUMS"
$lines = [System.Collections.Generic.List[string]]::new()
$checks = [System.Collections.Generic.List[string]]::new()
$failures = 0

function Add-Check([string]$Name, [bool]$Passed, [string]$Evidence) {
  $state = if ($Passed) { "PASS" } else { "FAIL" }
  $checks.Add("$state  $Name :: $Evidence")
  if (-not $Passed) { $script:failures++ }
}

$lines.Add("captured_at_utc=$((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))")
$lines.Add("lab_id=L00-01")
$lines.Add("profile=WS-WIN11-WSL2")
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
  Add-Check "Windows 11 host inventory" ($os.Caption -match "Windows 11") "$($os.Caption); build=$($os.BuildNumber)"
} catch {
  $lines.Add("os_inventory=unavailable")
  Add-Check "Windows host inventory" $false "Get-CimInstance failed"
}

$git = Get-Command git -ErrorAction SilentlyContinue
if ($git) {
  $gitVersion = (& git --version 2>&1 | Out-String).Trim()
  $lines.Add("git_version=$gitVersion")
  Add-Check "Git CLI" ($LASTEXITCODE -eq 0) $gitVersion
} else {
  $lines.Add("git_version=unavailable")
  Add-Check "Git CLI" $false "git executable not found"
}

$docker = Get-Command docker -ErrorAction SilentlyContinue
if ($docker) {
  $dockerVersion = (& docker --version 2>&1 | Out-String).Trim()
  $composeVersion = (& docker compose version 2>&1 | Out-String).Trim()
  $server = (& docker info --format 'version={{.ServerVersion}};os={{.OperatingSystem}};arch={{.Architecture}};cpus={{.NCPU}};memory_bytes={{.MemTotal}}' 2>&1 | Out-String).Trim()
  $dockerRc = $LASTEXITCODE
  $lines.Add("docker_client=$dockerVersion")
  $lines.Add("docker_compose=$composeVersion")
  $lines.Add("docker_server=$server")
  Add-Check "Docker CLI" ($dockerVersion -match "^Docker version")
  Add-Check "Docker Compose v2" ($composeVersion -match "Docker Compose version")
  Add-Check "Docker daemon reachable" ($dockerRc -eq 0) $server
} else {
  $lines.Add("docker_client=unavailable")
  $lines.Add("docker_compose=unavailable")
  $lines.Add("docker_server=unavailable")
  Add-Check "Docker CLI" $false "docker executable not found"
  Add-Check "Docker Compose v2" $false "docker executable not found"
  Add-Check "Docker daemon reachable" $false "docker executable not found"
}

$wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
if ($wsl) {
  $wslVersion = (& wsl.exe --version 2>&1 | Out-String).Trim()
  $wslStatus = (& wsl.exe --status 2>&1 | Out-String).Trim()
  $distroList = (& wsl.exe --list --verbose 2>&1 | Out-String)
  $wslListRc = $LASTEXITCODE
  $wsl2Count = ([regex]::Matches($distroList, '(?m)\s2\s*$')).Count
  $distroRelease = (& wsl.exe --exec bash -lc "grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release" 2>&1 | Out-String).Trim()
  $distroReleaseRc = $LASTEXITCODE

  $lines.Add("[wsl_version]")
  $lines.Add($wslVersion)
  $lines.Add("[wsl_status]")
  $lines.Add($wslStatus)
  $lines.Add("wsl2_distribution_count=$wsl2Count")
  $lines.Add("[wsl_distro_release]")
  $lines.Add($distroRelease)

  Add-Check "WSL CLI and status" ($wslListRc -eq 0) "wsl.exe available"
  Add-Check "At least one WSL2 distribution" ($wsl2Count -ge 1) "wsl2_distribution_count=$wsl2Count"
  Add-Check "WSL Linux distribution metadata" ($distroReleaseRc -eq 0) $distroRelease

  $windowsRepoPath = (Get-Location).Path
  $wslRepoPath = (& wsl.exe --exec wslpath -a $windowsRepoPath 2>&1 | Out-String).Trim()
  $wslPathRc = $LASTEXITCODE
  if ($wslPathRc -eq 0 -and $wslRepoPath -and $wslRepoPath -notmatch "'") {
    $wslCommand = "cd '$wslRepoPath' && bash labs/L00-01-workstation-readiness/validation/preflight.sh"
    $wslPreflight = (& wsl.exe --exec bash -lc $wslCommand 2>&1 | Out-String).Trim()
    $wslPreflightRc = $LASTEXITCODE
    $lines.Add("[wsl_preflight]")
    $lines.Add($wslPreflight)
    Add-Check "WSL repository path conversion" $true $wslRepoPath
    Add-Check "WSL2 Docker Desktop integration preflight" ($wslPreflightRc -eq 0) $wslPreflight
  } else {
    $lines.Add("wsl_preflight=not-run")
    Add-Check "WSL repository path conversion" $false "Run the helper from repository root; paths containing a single quote are unsupported"
    Add-Check "WSL2 Docker Desktop integration preflight" $false "WSL path conversion failed"
  }
} else {
  $lines.Add("wsl=unavailable")
  $lines.Add("wsl2_distribution_count=0")
  Add-Check "WSL CLI" $false "wsl.exe not found"
  Add-Check "At least one WSL2 distribution" $false "wsl.exe not found"
  Add-Check "WSL Linux distribution metadata" $false "wsl.exe not found"
  Add-Check "WSL repository path conversion" $false "wsl.exe not found"
  Add-Check "WSL2 Docker Desktop integration preflight" $false "wsl.exe not found"
}

$lines | Set-Content -Encoding utf8 $manifest
$checks | Set-Content -Encoding utf8 $preflight
"failure_count=$failures" | Add-Content -Encoding utf8 $preflight
Get-FileHash -Algorithm SHA256 $manifest,$preflight |
  ForEach-Object { "$($_.Hash.ToLower())  $([IO.Path]::GetFileName($_.Path))" } |
  Set-Content -Encoding ascii $hashes

Write-Output "EVIDENCE_DIR=$OutputDirectory"
Write-Output "PREFLIGHT_FAILURES=$failures"
if ($failures -gt 0) {
  Write-Error "L00-01 Windows workstation preflight failed. Review preflight.txt; no host configuration was changed."
  exit 1
}
Write-Output "PREFLIGHT: PASS"
