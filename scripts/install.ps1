<#
.SYNOPSIS
    一键将本仓库 packs/<角色>/ 下的 dsh-pet 角色包安装到本机 $DSH_HOME\dsh-pet\pet\ 并热重载。
.EXAMPLE
    .\scripts\install.ps1 gpt-dragon
    .\scripts\install.ps1 claude-small
    .\scripts\install.ps1 all
#>
param(
    [Parameter(Position = 0)]
    [string]$Pack = "all",
    [string]$DshHome = (Join-Path $env:USERPROFILE ".dsh"),
    [switch]$IncludeCodexPet
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PacksRoot = Join-Path $RepoRoot "packs"
$TargetPetDir = Join-Path $DshHome "dsh-pet\pet"

if (-not (Test-Path $TargetPetDir)) {
    New-Item -ItemType Directory -Force -Path $TargetPetDir | Out-Null
}

if ($Pack -eq "all") {
    $Targets = Get-ChildItem -Directory $PacksRoot
} else {
    $p = Join-Path $PacksRoot $Pack
    if (-not (Test-Path $p)) {
        $avail = (Get-ChildItem -Directory $PacksRoot | Select-Object -ExpandProperty Name) -join ", "
        throw "未找到角色包 '$Pack'。可用角色包：$avail"
    }
    $Targets = @(Get-Item $p)
}

foreach ($dir in $Targets) {
    $dshSrc = Join-Path $dir.FullName "dsh-pet"
    if (Test-Path $dshSrc) {
        Write-Host "Installing dsh-pet pack: $($dir.Name) -> $TargetPetDir"
        Copy-Item -Recurse -Force (Join-Path $dshSrc "*") $TargetPetDir
    }
    if ($IncludeCodexPet) {
        $codexSrc = Join-Path $dir.FullName "codex-pet"
        if (Test-Path $codexSrc) {
            $codexDst = Join-Path $env:USERPROFILE ".codex\pets\$($dir.Name)"
            New-Item -ItemType Directory -Force -Path $codexDst | Out-Null
            Write-Host "Installing Codex Pet: $($dir.Name) -> $codexDst"
            Copy-Item -Recurse -Force (Join-Path $codexSrc "*") $codexDst
        }
    }
}

# 尝试热重载正在运行的 DSH
try {
    $res = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:3080/dsh-pet-7340/reload" -TimeoutSec 3
    Write-Host "DSH hot-reload triggered: $($res | ConvertTo-Json -Compress)"
} catch {
    Write-Host "未检测到运行中的 DSH（3080 端口），重启 DSH 或右键托盘「重载配置」即可生效。"
}
