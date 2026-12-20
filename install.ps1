#requires -Version 5.1
<#
.SYNOPSIS
Install Humanise for the current user on Windows.

.DESCRIPTION
One line:
  irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex

By default it installs into the universal user folders every supported agent reads,
plus native folders for tools already present on this machine. No admin rights are needed.

Options when run as a file:
  .\install.ps1 -All          Install into every known user-wide agent folder.
  .\install.ps1 -Project      Install into .agents\skills and .claude\skills in the current folder.
  .\install.ps1 -Source DIR   Use a local skill folder or repository checkout.
  .\install.ps1 -Ref REF      Branch or tag to download (default: main).
  .\install.ps1 -Sha256 HASH  Verify the downloaded archive against this SHA-256 digest.
  .\install.ps1 -Backup       Save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it.
  .\install.ps1 -Uninstall    Remove installed copies from the selected target folders.
  .\install.ps1 -DryRun       Print the target folders without copying or removing anything.

Environment overrides:
  HUMANISE_REF         Branch or tag to download (default: main).
  HUMANISE_HOME        Home folder to install under (default: $HOME).
  HUMANISE_SHA256      SHA-256 digest to verify the downloaded archive.
  HUMANISE_BACKUP_DIR  Folder for -Backup copies (default: $HOME\.humanise\backups).
#>
[CmdletBinding()]
param(
  [string]$Source = "",
  [switch]$All,
  [switch]$Project,
  [string]$Ref = "",
  [string]$Sha256 = "",
  [switch]$Backup,
  [switch]$Uninstall,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Repo = "withkeshav/humanise"
$Name = "humanise"
if (-not $Ref) { $Ref = if ($env:HUMANISE_REF) { $env:HUMANISE_REF } else { "main" } }
$Hash = if ($Sha256) { $Sha256 } elseif ($env:HUMANISE_SHA256) { $env:HUMANISE_SHA256 } else { "" }
$HomeDir = if ($env:HUMANISE_HOME) { $env:HUMANISE_HOME } else { $HOME }

try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {
  # Older PowerShell versions may not allow changing this; Invoke-WebRequest will still try.
}

$TmpDir = Join-Path ([IO.Path]::GetTempPath()) ("humanise-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

function Has-Command([string]$NameToFind) {
  return [bool](Get-Command $NameToFind -ErrorAction SilentlyContinue)
}

function Find-SkillSource([string]$PathToCheck) {
  if (-not $PathToCheck) { return $null }
  if (Test-Path -LiteralPath (Join-Path $PathToCheck "SKILL.md")) { return (Resolve-Path -LiteralPath $PathToCheck).Path }
  $nested = Join-Path (Join-Path $PathToCheck "skills") $Name
  if (Test-Path -LiteralPath (Join-Path $nested "SKILL.md")) { return (Resolve-Path -LiteralPath $nested).Path }
  return $null
}

try {
  if (-not $Uninstall) {
    $Src = $null

    if ($Source) {
      $Src = Find-SkillSource $Source
      if (-not $Src) { throw "No SKILL.md found under $Source" }
    } elseif ($PSScriptRoot) {
      $Src = Find-SkillSource $PSScriptRoot
    }

    if (-not $Src) {
      $archive = "https://github.com/$Repo/archive/$Ref.zip"
      $zipPath = Join-Path $TmpDir "humanise.zip"
      Write-Host "Downloading Humanise ($Ref)..."
      Invoke-WebRequest -Uri $archive -OutFile $zipPath -UseBasicParsing
      if ($Hash) {
        if ($Hash.Trim() -notmatch '^[0-9a-fA-F]{64}$') { throw "-Sha256 needs a 64-character hex digest" }
        $actual = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne $Hash.Trim().ToLowerInvariant()) { throw "SHA-256 mismatch for downloaded archive" }
        Write-Host "Verified SHA-256."
      }
      Expand-Archive -LiteralPath $zipPath -DestinationPath $TmpDir -Force
      $skillFile = Get-ChildItem -LiteralPath $TmpDir -Recurse -Filter "SKILL.md" |
        Where-Object { $_.Directory.Name -eq $Name -and $_.Directory.Parent.Name -eq "skills" } |
        Select-Object -First 1
      if (-not $skillFile) { throw "SKILL.md was not found in the downloaded archive" }
      $Src = $skillFile.Directory.FullName
    }
  }

  $Targets = New-Object System.Collections.Generic.List[string]
  function Add-Target([string]$Root) {
    if ($Root -and -not $Targets.Contains($Root)) { $Targets.Add($Root) }
  }

  $HermesSkills = if ($env:HERMES_HOME) { Join-Path $env:HERMES_HOME "skills" } else { Join-Path $HomeDir ".hermes\skills" }
  $XdgConfig = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $HomeDir ".config" }
  $OpenCodeSkills = Join-Path (Join-Path $XdgConfig "opencode") "skills"

  if ($Project) {
    Add-Target (Join-Path (Join-Path (Get-Location).Path ".agents") "skills")
    Add-Target (Join-Path (Join-Path (Get-Location).Path ".claude") "skills")
  } elseif ($All) {
    Add-Target (Join-Path (Join-Path $HomeDir ".agents") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".claude") "skills")
    Add-Target $HermesSkills
    Add-Target $OpenCodeSkills
    Add-Target (Join-Path (Join-Path (Join-Path $HomeDir ".gemini") "config") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".gemini") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".cursor") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".copilot") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".grok") "skills")
  } else {
    Add-Target (Join-Path (Join-Path $HomeDir ".agents") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".claude") "skills")
    Add-Target $HermesSkills

    if ((Test-Path -LiteralPath (Join-Path $XdgConfig "opencode")) -or (Has-Command "opencode")) {
      Add-Target $OpenCodeSkills
    }
    if ((Test-Path -LiteralPath (Join-Path (Join-Path $HomeDir ".gemini") "config")) -or (Has-Command "antigravity") -or (Has-Command "agy")) {
      Add-Target (Join-Path (Join-Path (Join-Path $HomeDir ".gemini") "config") "skills")
    }
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".gemini")) -or (Has-Command "gemini") -or (Has-Command "antigravity") -or (Has-Command "agy")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".gemini") "skills")
    }
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".cursor")) -or (Has-Command "cursor") -or (Has-Command "agent")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".cursor") "skills")
    }
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".copilot")) -or (Has-Command "copilot")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".copilot") "skills")
    }
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".grok")) -or (Has-Command "grok")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".grok") "skills")
    }
  }

  $BackupRoot = if ($env:HUMANISE_BACKUP_DIR) { $env:HUMANISE_BACKUP_DIR } else { Join-Path $HomeDir ".humanise\backups" }
  if ($Uninstall) {
    Write-Host "Uninstalling Humanise..."
    foreach ($root in $Targets) {
      $dest = Join-Path $root $Name
      if ($DryRun) {
        Write-Host "  would remove $dest"
        continue
      }
      if (Test-Path -LiteralPath $dest) {
        Remove-Item -LiteralPath $dest -Recurse -Force
        Write-Host "  - removed $dest"
      } else {
        Write-Host "  = not installed: $dest"
      }
    }
    return
  }

  Write-Host "Installing Humanise..."
  $BackupCount = 0
  foreach ($root in $Targets) {
    $dest = Join-Path $root $Name
    if ($DryRun) {
      Write-Host "  would install to $dest"
      continue
    }
    if ($Backup -and (Test-Path -LiteralPath $dest)) {
      New-Item -ItemType Directory -Path $BackupRoot -Force | Out-Null
      $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd'T'HHmmss'Z'")
      $backupPath = Join-Path $BackupRoot ("humanise-" + $stamp + "-" + $BackupCount)
      $BackupCount = $BackupCount + 1
      Copy-Item -LiteralPath $dest -Destination $backupPath -Recurse -Force
      Write-Host "  backed up previous copy to $backupPath"
    }
    if (Test-Path -LiteralPath $dest) {
      Remove-Item -LiteralPath $dest -Recurse -Force
    }
    New-Item -ItemType Directory -Path $root -Force | Out-Null
    Copy-Item -LiteralPath $Src -Destination $dest -Recurse -Force
    Write-Host "  + $dest"
  }

  if (-not $DryRun) {
    Write-Host ""
    Write-Host "Done. Restart your AI tool if Humanise does not appear."
    Write-Host "Claude Code, Antigravity, Hermes, Grok Build: /humanise"
    Write-Host 'Codex: $humanise or /skills'
    Write-Host "ChatGPT desktop: @humanise"
    Write-Host "OpenCode, Cursor, Gemini CLI, Copilot: ask for the Humanise skill."
    Write-Host "Gemini Apps, Grok web, Claude web, ChatGPT web: upload dist\gemini\humanise\SKILL.md or paste dist\humanise-prompt.md."
  }
} finally {
  if (Test-Path -LiteralPath $TmpDir) {
    Remove-Item -LiteralPath $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
  }
}
