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
  .\install.ps1 -Update       Refresh every currently detected installed copy and Codex custom agents.
  .\install.ps1 -Project      Install into .agents\skills, .claude\skills, .grok\skills, and .codex\agents in the current folder.
  .\install.ps1 -Source DIR   Use a local skill folder or repository checkout.
  .\install.ps1 -Ref REF      Release tag to download, or main/branch/commit for a source archive (default: latest). Source archives require -Sha256 or -AllowSourceFallback.
  .\install.ps1 -Sha256 HASH  Verify the download against this SHA-256 digest (release assets verify SHA256SUMS.txt by default).
  .\install.ps1 -Backup       Save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it.
  .\install.ps1 -Uninstall    Remove installed copies from the selected target folders.
  .\install.ps1 -DryRun       Print the target folders without copying, removing, or downloading.
  .\install.ps1 -AllowSourceFallback  Permit an unverified source archive if a release asset download fails or a branch ref is used without -Sha256.

Environment overrides:
  HUMANISE_REF         Release tag, branch, commit, or latest to download (default: latest).
  HUMANISE_HOME        Home folder to install under (default: $HOME).
  HUMANISE_SHA256      SHA-256 digest to verify the download.
  HUMANISE_ALLOW_SOURCE_FALLBACK  1 to allow the explicit legacy source-archive fallback.
  HUMANISE_BACKUP_DIR  Folder for -Backup copies (default: $HOME\.humanise\backups).
  HERMES_HOME          Hermes home folder (default: $HOME\AppData\Local\hermes when unset).
  CODEX_HOME           Codex config folder (default: $HOME\.codex).
#>
[CmdletBinding()]
param(
  [string]$Source = "",
  [switch]$All,
  [switch]$Update,
  [switch]$Project,
  [string]$Ref = "",
  [string]$Sha256 = "",
  [switch]$Backup,
  [switch]$Uninstall,
  [switch]$DryRun,
  [switch]$AllowSourceFallback
)

$ErrorActionPreference = "Stop"
$Repo = "withkeshav/humanise"
$Name = "humanise"
if (-not $Ref) { $Ref = if ($env:HUMANISE_REF) { $env:HUMANISE_REF } else { "latest" } }
$Hash = if ($Sha256) { $Sha256 } elseif ($env:HUMANISE_SHA256) { $env:HUMANISE_SHA256 } else { "" }
$HomeDir = if ($env:HUMANISE_HOME) { $env:HUMANISE_HOME } else { $HOME }
if ($env:HUMANISE_ALLOW_SOURCE_FALLBACK -eq "1") { $AllowSourceFallback = $true }

try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {
  # Older PowerShell versions may not allow changing this; Invoke-WebRequest will still try.
}

$TmpDir = Join-Path ([IO.Path]::GetTempPath()) ("humanise-" + [Guid]::NewGuid().ToString("N"))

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

    if (-not $Src -and -not $DryRun) {
      New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null
      $zipPath = Join-Path $TmpDir "humanise.zip"
      $assetName = "humanise.zip"
      $releaseBase = $null
      if ($Ref -eq "latest") {
        $releaseBase = "https://github.com/$Repo/releases/latest/download"
      } elseif ($Ref -match '^v[0-9]') {
        $releaseBase = "https://github.com/$Repo/releases/download/$Ref"
      }

      if ($releaseBase) {
        Write-Host "Downloading Humanise ($Ref release asset)..."
        try {
          Invoke-WebRequest -Uri "$releaseBase/$assetName" -OutFile $zipPath -UseBasicParsing
        } catch {
          if (-not $AllowSourceFallback) {
            throw "Could not download release asset $assetName for $Ref; refusing an unverified source-archive fallback. Pass -AllowSourceFallback to opt in."
          }
          if ($Ref -eq "latest") {
            Write-Host "Warning: latest release asset unavailable; using the unverified main branch archive because -AllowSourceFallback was set."
            Invoke-WebRequest -Uri "https://github.com/$Repo/archive/main.zip" -OutFile $zipPath -UseBasicParsing
          } else {
            Write-Host "Warning: release asset unavailable; using the unverified $Ref source archive because -AllowSourceFallback was set."
            Invoke-WebRequest -Uri "https://github.com/$Repo/archive/$Ref.zip" -OutFile $zipPath -UseBasicParsing
          }
          $releaseBase = $null
        }
        if ($releaseBase -and -not $Hash) {
          $sumsPath = Join-Path $TmpDir "SHA256SUMS.txt"
          Invoke-WebRequest -Uri "$releaseBase/SHA256SUMS.txt" -OutFile $sumsPath -UseBasicParsing
          $sumsText = Get-Content -LiteralPath $sumsPath -Raw
          $Hash = ($sumsText -split "`r?`n") | ForEach-Object {
            $parts = $_.Trim() -split '\s+'
            if ($parts.Count -ge 2 -and $parts[1] -eq $assetName) { $parts[0] }
          } | Select-Object -First 1
          if (-not $Hash) { throw "No SHA-256 entry for $assetName in release SHA256SUMS.txt" }
        }
      } else {
        if (-not $Hash -and -not $AllowSourceFallback) {
          throw "$Ref is a source archive without a pinned SHA-256; pass -Sha256 HASH or -AllowSourceFallback to opt in."
        }
        if (-not $Hash -and $AllowSourceFallback) {
          Write-Host "Warning: downloading unverified source archive because -AllowSourceFallback was set."
        }
        Write-Host "Downloading Humanise ($Ref archive)..."
        Invoke-WebRequest -Uri "https://github.com/$Repo/archive/$Ref.zip" -OutFile $zipPath -UseBasicParsing
      }

      if ($Hash) {
        if ($Hash.Trim() -notmatch '^[0-9a-fA-F]{64}$') { throw "-Sha256 needs a 64-character hex digest" }
        $actual = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne $Hash.Trim().ToLowerInvariant()) { throw "SHA-256 mismatch for download" }
        Write-Host "Verified SHA-256."
      }
      Add-Type -AssemblyName System.IO.Compression.FileSystem
      $archive = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
      try {
        foreach ($entry in $archive.Entries) {
          $memberName = $entry.FullName -replace '\\', '/'
          if ($memberName.StartsWith('/') -or $memberName -match '^[A-Za-z]:' -or $memberName -match '(^|/)\.\.?(/|$)' -or $entry.FullName -match '\\') {
            throw "Refusing archive with unsafe member path: $($entry.FullName)"
          }
          if (($entry.ExternalAttributes -band 0xF0000000) -eq 0xA0000000) {
            throw "Refusing archive with symlink member: $($entry.FullName)"
          }
        }
      } finally {
        $archive.Dispose()
      }
      Expand-Archive -LiteralPath $zipPath -DestinationPath $TmpDir -Force
      $skillFile = Get-ChildItem -LiteralPath $TmpDir -Recurse -Filter "SKILL.md" |
        Where-Object { $_.Directory.Name -eq $Name } |
        Select-Object -First 1
      if (-not $skillFile) { throw "SKILL.md was not found in the download" }
      $Src = $skillFile.Directory.FullName
    }
  }

  $Targets = New-Object System.Collections.Generic.List[string]
  function Add-Target([string]$Root) {
    if ($Root -and -not $Targets.Contains($Root)) { $Targets.Add($Root) }
  }

  $HermesRoot = if ($env:HERMES_HOME) { $env:HERMES_HOME } else { Join-Path (Join-Path (Join-Path $HomeDir "AppData") "Local") "hermes" }
  $HermesSkills = Join-Path $HermesRoot "skills"
  $XdgConfig = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $HomeDir ".config" }
  $OpenCodeSkills = Join-Path (Join-Path $XdgConfig "opencode") "skills"
  $CodexBase = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HomeDir ".codex" }

  $CodexAgentsRoot = $null
  if ($Update) {
    foreach ($candidate in @(
      (Join-Path (Join-Path $HomeDir ".agents") "skills"),
      (Join-Path (Join-Path $HomeDir ".claude") "skills"),
      $HermesSkills,
      $OpenCodeSkills,
      (Join-Path (Join-Path (Join-Path $HomeDir ".gemini") "config") "skills"),
      (Join-Path (Join-Path $HomeDir ".cursor") "skills"),
      (Join-Path (Join-Path $HomeDir ".grok") "skills"),
      (Join-Path (Join-Path (Get-Location).Path ".agents") "skills"),
      (Join-Path (Join-Path (Get-Location).Path ".claude") "skills"),
      (Join-Path (Join-Path (Get-Location).Path ".grok") "skills")
    )) {
      $candidateDest = Join-Path $candidate $Name
      if (Test-Path -LiteralPath $candidateDest) { Add-Target $candidate }
    }
    if ((Test-Path -LiteralPath $CodexBase) -or (Has-Command "codex")) {
      $CodexAgentsRoot = Join-Path $CodexBase "agents"
    }
    $projectCodex = Join-Path (Join-Path (Join-Path (Get-Location).Path ".codex") "agents") "humanise_*.toml"
    if (Test-Path -Path $projectCodex) {
      $CodexAgentsRoot = Join-Path (Join-Path (Get-Location).Path ".codex") "agents"
    }
  } elseif ($Project) {
    Add-Target (Join-Path (Join-Path (Get-Location).Path ".agents") "skills")
    Add-Target (Join-Path (Join-Path (Get-Location).Path ".claude") "skills")
    Add-Target (Join-Path (Join-Path (Get-Location).Path ".grok") "skills")
    $CodexAgentsRoot = Join-Path (Join-Path (Get-Location).Path ".codex") "agents"
  } elseif ($All) {
    Add-Target (Join-Path (Join-Path $HomeDir ".agents") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".claude") "skills")
    Add-Target $HermesSkills
    Add-Target $OpenCodeSkills
    Add-Target (Join-Path (Join-Path (Join-Path $HomeDir ".gemini") "config") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".cursor") "skills")
    Add-Target (Join-Path (Join-Path $HomeDir ".grok") "skills")
    $CodexAgentsRoot = Join-Path $CodexBase "agents"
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
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".cursor")) -or (Has-Command "cursor") -or (Has-Command "agent")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".cursor") "skills")
    }
    if ((Test-Path -LiteralPath (Join-Path $HomeDir ".grok")) -or (Has-Command "grok")) {
      Add-Target (Join-Path (Join-Path $HomeDir ".grok") "skills")
    }
    if ((Test-Path -LiteralPath $CodexBase) -or (Has-Command "codex")) {
      $CodexAgentsRoot = Join-Path $CodexBase "agents"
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
    if ($CodexAgentsRoot) {
      if ($DryRun) {
        Write-Host "  would remove Codex custom agents from $CodexAgentsRoot"
      } else {
        $existingAgents = @(Get-ChildItem -LiteralPath $CodexAgentsRoot -Filter "humanise_*.toml" -File -ErrorAction SilentlyContinue)
        if ($existingAgents.Count -gt 0) {
          foreach ($agentFile in $existingAgents) {
            Remove-Item -LiteralPath $agentFile.FullName -Force
          }
          Write-Host "  - removed $($existingAgents.Count) Codex custom agent file(s) from $CodexAgentsRoot"
        } else {
          Write-Host "  = not installed: Codex custom agents in $CodexAgentsRoot"
        }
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

  if ($CodexAgentsRoot) {
    if ($DryRun) {
      Write-Host "  would install Codex custom agents to $CodexAgentsRoot"
    } else {
      New-Item -ItemType Directory -Path $CodexAgentsRoot -Force | Out-Null
      $existingAgents = @(Get-ChildItem -LiteralPath $CodexAgentsRoot -Filter "humanise_*.toml" -File -ErrorAction SilentlyContinue)
      if ($Backup -and $existingAgents.Count -gt 0) {
        New-Item -ItemType Directory -Path $BackupRoot -Force | Out-Null
        $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd'T'HHmmss'Z'")
        $backupPath = Join-Path $BackupRoot ("humanise-codex-agents-" + $stamp)
        New-Item -ItemType Directory -Path $backupPath -Force | Out-Null
        foreach ($agentFile in $existingAgents) {
          Copy-Item -LiteralPath $agentFile.FullName -Destination (Join-Path $backupPath $agentFile.Name) -Force
        }
        Write-Host "  backed up previous Codex custom agents to $backupPath"
      }
      foreach ($agentFile in $existingAgents) {
        Remove-Item -LiteralPath $agentFile.FullName -Force
      }
      Copy-Item -Path (Join-Path (Join-Path $Src "agents") "humanise_*.toml") -Destination $CodexAgentsRoot -Force
      Write-Host "  + Codex custom agents in $CodexAgentsRoot"
    }
  }

  if (-not $DryRun) {
    Write-Host ""
    Write-Host "Done. Restart your AI tool if Humanise does not appear."
    Write-Host "Claude Code, Antigravity, Hermes, Grok Build: /humanise"
    Write-Host 'Codex: $humanise or /skills'
    Write-Host "ChatGPT desktop: @humanise"
    Write-Host "OpenCode, Cursor, Antigravity: ask for the Humanise skill."
    Write-Host "Gemini web app: upload platforms\gemini-web-app\SKILL.md. Grok web app: upload platforms\grok-web-app\SKILL.md."
    Write-Host "Claude Desktop, claude.ai, Duet: add the withkeshav/humanise marketplace, or upload platforms\claude-desktop\humanise-plugin.zip."
    Write-Host "ChatGPT web and chats without skills: upload dist\humanise.zip or paste dist\humanise-prompt.md."
    Write-Host ""
    Write-Host "Updates: copied folders are not auto-updated by npm or npx."
    Write-Host "Refresh detected copies: powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update (or python scripts/install.py --update)"
    Write-Host "npx skills installs: rerun npx skills add withkeshav/humanise, then copy humanise_*.toml to ~/.codex/agents/ for Codex specialists."
    $verifyScript = Join-Path (Join-Path (Join-Path (Join-Path (Get-Location).Path ".agents") "skills") $Name) "scripts\humanise.py"
    if (-not (Test-Path -LiteralPath $verifyScript)) {
      $verifyScript = Join-Path (Join-Path (Join-Path (Join-Path $HomeDir ".agents") "skills") $Name) "scripts\humanise.py"
    }
    if (Test-Path -LiteralPath $verifyScript) {
      Write-Host "Verify if Python 3.9+ is installed: python `"$verifyScript`" doctor"
    }
  }
} finally {
  if ($TmpDir -and (Test-Path -LiteralPath $TmpDir)) {
    Remove-Item -LiteralPath $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
  }
}
