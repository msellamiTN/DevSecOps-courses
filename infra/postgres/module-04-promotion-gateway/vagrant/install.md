<#
.SYNOPSIS
  Met à jour C:\formation-cicd\environnement (copie de 03-environnement faite à l'atelier 00) depuis le dépôt
  de la formation, puis reprovisionne la VM cicd (vagrant reload cicd --provision).

.DESCRIPTION
  1. Télécharge le dépôt (git clone superficiel ; à défaut de Git, archive .zip) dans un dossier temporaire.
  2. Compare chaque fichier de 03-environnement avec la copie locale (empreinte SHA-256) : seuls les fichiers
     nouveaux ou modifiés sont copiés. Les fichiers remplacés sont d'abord sauvegardés.
     Rien n'est jamais supprimé : .vagrant\ (clés SSH des VM), .mylab-adresses.json, docker\.env sont préservés.
  3. Disque virtuel de la VM cicd : agrandi à -DisqueGo Go (défaut 60) s'il est plus petit (VM arrêtée, Resize-VHD).
     Jamais réduit.
  4. vagrant reload cicd --no-provision, puis extension du volume racine dans la VM (vagrant/provision/00-disque.sh :
     partition, LVM, ext4), puis vagrant provision cicd : nouveaux réglages du Vagrantfile, scripts recopiés dans
     ~/formation. L'extension passe AVANT le provisionnement : sur un disque plein, les copies et apt-get échoueraient.
     Le provisionnement conserve docker/.env et les données des conteneurs.
  5. reseau\mettre-a-jour-hosts-windows.ps1 : cicd.mylab / k8s.mylab réinscrits dans le hosts de Windows (IP DHCP).

  À lancer dans PowerShell ADMINISTRATEUR (exigé par Hyper-V) :
      PS> .\mettre-a-jour-environnement.ps1
      PS> .\mettre-a-jour-environnement.ps1 -DisqueGo 80       # disque de cicd porté à 80 Go
      PS> .\mettre-a-jour-environnement.ps1 -DisqueGo 0        # ne pas toucher au disque virtuel
      PS> .\mettre-a-jour-environnement.ps1 -SansReload        # copie seulement (ni disque, ni reload)
  Première fois (script pas encore présent sur le poste) :
      PS> & ([scriptblock]::Create((Invoke-RestMethod https://gitlab.com/meddeb/formation-cicd/-/raw/main/03-environnement/mettre-a-jour-environnement.ps1)))

.PARAMETER Depot
  URL du dépôt de la formation (défaut https://gitlab.com/meddeb/formation-cicd).
.PARAMETER Branche
  Branche à utiliser (défaut main).
.PARAMETER Cible
  Copie locale de 03-environnement (défaut C:\formation-cicd\environnement).
.PARAMETER DisqueGo
  Taille minimale du disque virtuel de la VM cicd, en Go (défaut 60 ; 0 : ne pas le modifier). Le volume racine
  est de toute façon étendu à tout le disque.
.PARAMETER SansReload
  Copier les fichiers sans toucher à la VM (ni disque, ni reload).
#>
[CmdletBinding()]
param(
  [string]$Depot   = 'https://gitlab.com/meddeb/formation-cicd',
  [string]$Branche = 'main',
  [string]$Cible   = 'C:\formation-cicd\environnement',
  [ValidateRange(0, 2040)][int]$DisqueGo = 60,
  [switch]$SansReload
)
$ErrorActionPreference = 'Stop'
$ProgressPreference    = 'SilentlyContinue'      # Invoke-WebRequest est très lent avec la barre de progression (PowerShell 5.1)
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Jamais écrasés ni supprimés : état local du poste et des VM
$exclus = '(^|\\)(\.git|\.vagrant)(\\|$)|(^|\\)desktop\.ini$|(^|\\)\.mylab-adresses\.json$|(^|\\)docker\\\.env$'

# ---------------------------------------------------------------- 0. Prérequis
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
           [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $SansReload -and -not $admin) { throw "Lancez PowerShell en ADMINISTRATEUR (Hyper-V l'exige pour vagrant reload), ou ajoutez -SansReload." }
if (-not (Test-Path (Join-Path $Cible 'vagrant\Vagrantfile'))) {
  throw "$Cible\vagrant\Vagrantfile introuvable : la copie de l'atelier 00 est-elle ailleurs ? Utilisez -Cible <dossier>."
}
if (-not $SansReload -and -not (Get-Command vagrant -ErrorAction SilentlyContinue)) { throw "vagrant introuvable dans le PATH." }

# ---------------------------------------------------------------- 1. Téléchargement
$tmp = Join-Path $env:TEMP ("formation-cicd-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
  $clone = Join-Path $tmp 'depot'
  if (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "==> git clone $Depot ($Branche)"
    # core.autocrlf=false : fichiers identiques au dépôt (fins de ligne LF des scripts Linux, empreintes comparables)
    & git -c core.autocrlf=false clone --quiet --depth 1 --branch $Branche "$Depot.git" $clone
    if ($LASTEXITCODE -ne 0) { throw "git clone a échoué (URL, branche, réseau, ou limite de débit de gitlab.com : réessayez dans quelques minutes)." }
  } else {
    $nom = ($Depot.TrimEnd('/') -split '/')[-1]
    $zip = Join-Path $tmp 'depot.zip'
    $url = "$($Depot.TrimEnd('/'))/-/archive/$Branche/$nom-$Branche.zip"
    Write-Host "==> Git absent : téléchargement de l'archive $url"
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip
    Expand-Archive -Path $zip -DestinationPath $tmp
    $clone = (Get-ChildItem $tmp -Directory | Where-Object Name -ne 'depot' | Select-Object -First 1).FullName
  }

  # 03-environnement à la racine du dépôt, ou dépôt = contenu de 03-environnement
  $source = Join-Path $clone '03-environnement'
  if (-not (Test-Path $source)) {
    if (Test-Path (Join-Path $clone 'vagrant\Vagrantfile')) { $source = $clone }
    else { throw "Le dépôt ne contient pas de dossier 03-environnement." }
  }
  Write-Host "    source : $source"

  # ---------------------------------------------------------------- 2. Comparaison et copie
  $sauvegarde = "$Cible-sauvegarde-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
  $nouveaux = @(); $modifies = @()
  # Racine prise dans l'énumération elle-même : $env:TEMP peut être un nom court (C:\Users\ADMINI~1\...) que
  # Get-ChildItem développe en nom long (Administrateur) ; Resolve-Path ne le fait pas, d'où un décalage.
  $racine = Split-Path -Parent (Get-ChildItem -LiteralPath $source -Force | Select-Object -First 1).FullName
  foreach ($f in Get-ChildItem -LiteralPath $source -Recurse -File -Force) {
    if (-not $f.FullName.StartsWith($racine + '\', [StringComparison]::OrdinalIgnoreCase)) {
      throw "Chemin inattendu : $($f.FullName) n'est pas sous $racine"
    }
    $rel = $f.FullName.Substring($racine.Length + 1)
    if ($rel -match $exclus) { continue }
    $dest = Join-Path $Cible $rel
    if (Test-Path $dest) {
      if ((Get-FileHash $f.FullName -Algorithm SHA256).Hash -eq (Get-FileHash $dest -Algorithm SHA256).Hash) { continue }
      $copie = Join-Path $sauvegarde $rel
      New-Item -ItemType Directory -Force -Path (Split-Path $copie) | Out-Null
      Copy-Item $dest $copie -Force
      $modifies += $rel
    } else { $nouveaux += $rel }
    New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
    Copy-Item $f.FullName $dest -Force
  }

  Write-Host ""
  if ($nouveaux.Count + $modifies.Count -eq 0) { Write-Host "Copie locale déjà à jour : aucun fichier changé." }
  else {
    $nouveaux | ForEach-Object { Write-Host "  + $_" -ForegroundColor Green }
    $modifies | ForEach-Object { Write-Host "  ~ $_" -ForegroundColor Yellow }
    Write-Host "$($nouveaux.Count) nouveau(x), $($modifies.Count) modifié(s)."
    if ($modifies.Count) { Write-Host "Anciennes versions sauvegardées dans $sauvegarde" }
  }
  if (-not (Test-Path (Join-Path $Cible 'scripts\gitlab-local.sh'))) {
    Write-Warning "scripts\gitlab-local.sh absent du dépôt : la version publiée ne contient pas encore GitLab local."
  }
}
finally {
  Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}

if ($SansReload) { Write-Host "VM non modifiée (-SansReload) : relancez le script sans -SansReload pour le disque et le provisionnement."; exit 0 }
$nomVm      = 'mylab-cicd'                                  # h.vmname du Vagrantfile
$vagrantDir = Join-Path $Cible 'vagrant'
Push-Location $vagrantDir
try {
  # -------------------------------------------------------------- 3. Disque virtuel de cicd
  if ($DisqueGo -gt 0) {
    $disque = Get-VMHardDiskDrive -VMName $nomVm -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $disque) { Write-Warning "VM $nomVm absente de Hyper-V : taille du disque virtuel non vérifiée." }
    else {
      $taille = (Get-VHD -Path $disque.Path).Size
      $voulu  = [uint64]$DisqueGo * 1GB
      Write-Host ""
      if ($taille -lt $voulu) {
        Write-Host "==> Disque virtuel de $nomVm : $([math]::Round($taille / 1GB)) Go -> $DisqueGo Go (VM arrêtée le temps de l'opération)"
        & vagrant halt cicd
        if ($LASTEXITCODE -ne 0) { throw "vagrant halt a échoué (code $LASTEXITCODE)" }
        Resize-VHD -Path $disque.Path -SizeBytes $voulu
        Write-Host "    disque virtuel agrandi : $([math]::Round((Get-VHD -Path $disque.Path).Size / 1GB)) Go"
      } else {
        Write-Host "==> Disque virtuel de $nomVm : $([math]::Round($taille / 1GB)) Go (au moins $DisqueGo Go) : inchangé"
      }
    }
  }

  # -------------------------------------------------------------- 4. Redémarrage, extension du volume, provisionnement
  Write-Host ""
  Write-Host "==> vagrant reload cicd --no-provision (redémarrage de la VM, nouveaux réglages du Vagrantfile)"
  & vagrant reload cicd --no-provision
  if ($LASTEXITCODE -ne 0) { throw "vagrant reload a échoué (code $LASTEXITCODE) : voir 03-environnement\docs\depannage.md" }

  # Avant le provisionnement : sur un disque plein, les provisionneurs de copie et apt-get échoueraient.
  Write-Host ""
  Write-Host "==> Volume racine de la VM étendu à tout le disque (provision\00-disque.sh)"
  & vagrant ssh cicd -c "sudo apt-get clean; sudo journalctl --vacuum-size=50M > /dev/null 2>&1; true"   # place pour l'envoi du script
  & vagrant upload (Join-Path $vagrantDir 'provision\00-disque.sh') /home/vagrant/00-disque.sh cicd
  & vagrant ssh cicd -c "sudo bash /home/vagrant/00-disque.sh; rc=`$?; rm -f /home/vagrant/00-disque.sh; exit `$rc"
  if ($LASTEXITCODE -ne 0) { Write-Warning "Extension du volume en échec (code $LASTEXITCODE) : voir docs\installation.md, « Disque plein ». Le provisionnement est tenté quand même." }

  Write-Host ""
  Write-Host "==> vagrant provision cicd (scripts recopiés dans ~/formation, ≈ 2 à 3 min)"
  & vagrant provision cicd
  if ($LASTEXITCODE -ne 0) { throw "vagrant provision a échoué (code $LASTEXITCODE) : voir 03-environnement\docs\depannage.md" }
}
finally { Pop-Location }

# ---------------------------------------------------------------- 5. Fichier hosts de Windows
# Le reload change souvent l'IP DHCP de cicd : cicd.mylab réinscrit dans le hosts de Windows, cache DNS vidé.
Write-Host ""
Write-Host "==> Fichier hosts de Windows (reseau\mettre-a-jour-hosts-windows.ps1)"
try { & (Join-Path $Cible 'reseau\mettre-a-jour-hosts-windows.ps1') }
catch { Write-Warning "Mise à jour du fichier hosts en échec : $($_.Exception.Message). Relancez .\reseau\mettre-a-jour-hosts-windows.ps1" }

Write-Host ""
Write-Host "VM cicd reprovisionnée. Étapes suivantes, dans la VM (vagrant ssh cicd) :" -ForegroundColor Green
Write-Host "    df -h /                                     # 40 Go au moins"
Write-Host "    ~/formation/scripts/gitlab-local.sh verifier   # ou « tout » si GitLab local n'est pas encore installé"
