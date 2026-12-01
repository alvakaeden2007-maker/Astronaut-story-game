# One-time setup after you have created the Unreal project (First Person, C++, named StoryGame)
# inside this repository folder. From the repo folder in PowerShell:
#
#   powershell -ExecutionPolicy Bypass -File Tools\setup_project.ps1
#
# It:
#   1. copies GameCode\Story\ into StoryGame\Source\StoryGame\Story\ (doors, interaction,
#      dialogue, story flags, save/load)
#   2. enables the Python Editor Script Plugin and Editor Scripting Utilities in StoryGame.uproject
#   3. turns on Python "Remote Execution" in Config\DefaultEngine.ini so Tools\ue_run.py (and Claude,
#      when connected to this PC) can run scripts in the open editor
# Safe to run again.

param([string]$Project = "")

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot

# find the Unreal project in the repo (any name: StoryGame, AstronautStory, ...)
if ($Project -eq "") {
    $found = Get-ChildItem -Path $Repo -Filter *.uproject -Recurse -Depth 2 -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch "\\(Intermediate|Saved|Binaries)\\" } | Select-Object -First 1
    if (-not $found) {
        Write-Error "No .uproject found in $Repo. Create the Unreal project first: Games > First Person > C++, with Project Location = $Repo."
    }
    $Project = $found.BaseName
    $ProjDir = $found.DirectoryName
} else {
    $ProjDir = Join-Path $Repo $Project
}
$UProject = Join-Path $ProjDir "$Project.uproject"
Write-Host "Unreal project: $UProject"

# 1. gameplay code
$Dst = Join-Path $ProjDir "Source\$Project\Story"
New-Item -ItemType Directory -Force -Path $Dst | Out-Null
$Api = $Project.ToUpper() + "_API"
Get-ChildItem -Path (Join-Path $Repo "GameCode\Story") -File | ForEach-Object {
    $code = Get-Content $_.FullName -Raw
    $code = $code -replace "STORYGAME_API", $Api   # export macro must match the module name
    Set-Content -Path (Join-Path $Dst $_.Name) -Value $code -Encoding UTF8 -NoNewline
}
Write-Host "Copied gameplay code to $Dst (module $Project, $Api)"

# 2. plugins
$json = Get-Content $UProject -Raw | ConvertFrom-Json
if (-not $json.PSObject.Properties["Plugins"]) {
    $json | Add-Member -NotePropertyName Plugins -NotePropertyValue @()
}
$plugins = @($json.Plugins)
foreach ($name in @("PythonScriptPlugin", "EditorScriptingUtilities")) {
    $p = $plugins | Where-Object { $_.Name -eq $name }
    if ($p) { $p.Enabled = $true }
    else { $plugins += [pscustomobject]@{ Name = $name; Enabled = $true } }
}
$json.Plugins = $plugins
$json | ConvertTo-Json -Depth 10 | Set-Content -Path $UProject -Encoding UTF8
Write-Host "Enabled Python + Editor Scripting plugins in $Project.uproject"

# 3. remote execution for Python
$Ini = Join-Path $ProjDir "Config\DefaultEngine.ini"
$section = "[/Script/PythonScriptPlugin.PythonScriptPluginSettings]"
$text = if (Test-Path $Ini) { Get-Content $Ini -Raw } else { "" }
if ($text -notmatch [regex]::Escape($section)) {
    Add-Content -Path $Ini -Value "`r`n$section`r`nbRemoteExecution=True`r`nbDeveloperMode=True`r`n"
    Write-Host "Enabled Python remote execution in Config\DefaultEngine.ini"
} else {
    Write-Host "Python settings already present in DefaultEngine.ini (check bRemoteExecution=True)"
}

Write-Host ""
Write-Host "Done. Next: double-click $UProject and click Yes to rebuild the modules."
