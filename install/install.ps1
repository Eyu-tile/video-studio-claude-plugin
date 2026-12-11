# Video Studio installer for Windows. Double-click "Install Video Studio.bat" instead of running this by hand.
# Video Studio's tools run in Git Bash (Claude Code on Windows uses Git Bash too), so this makes sure Git for
# Windows is present, then runs the same installer as macOS and Linux inside it.
param([Parameter(ValueFromRemainingArguments = $true)] [string[]] $Rest)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Write-Host "Video Studio installer" -ForegroundColor White

function Find-GitBash {
  $cands = @("$env:ProgramFiles\Git\bin\bash.exe", "${env:ProgramFiles(x86)}\Git\bin\bash.exe", "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe")
  if ($env:CLAUDE_CODE_GIT_BASH_PATH) { $cands = @($env:CLAUDE_CODE_GIT_BASH_PATH) + $cands }
  foreach ($c in $cands) { if ($c -and (Test-Path $c)) { return $c } }
  $g = Get-Command git -ErrorAction SilentlyContinue
  if ($g) { $b = Join-Path (Split-Path -Parent (Split-Path -Parent $g.Source)) 'bin\bash.exe'; if (Test-Path $b) { return $b } }
  return $null
}

$bash = Find-GitBash
if (-not $bash) {
  Write-Host "  Git for Windows (Git Bash) is needed. Installing it with winget..." -ForegroundColor Yellow
  if (Get-Command winget -ErrorAction SilentlyContinue) {
    winget install -e --id Git.Git --silent --accept-package-agreements --accept-source-agreements | Out-Null
    $bash = Find-GitBash
  }
  if (-not $bash) {
    Write-Host "  Please install Git for Windows from https://git-scm.com/download/win, then run this installer again." -ForegroundColor Red
    exit 1
  }
}
# the agents' command-line tools (claude, codex) live on the user's PATH; pass it through
$env:PATH = [Environment]::GetEnvironmentVariable('PATH', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('PATH', 'User') + ';' + $env:PATH
$script = ($here -replace '\\', '/') + '/install/install.sh'
# single-quote each word for bash (a folder like C:\Users\O'Brien\Downloads, arguments with spaces)
function Quote-Bash([string] $s) { "'" + ($s -replace "'", "'\''") + "'" }
$argline = ($Rest | ForEach-Object { Quote-Bash $_ }) -join ' '
& $bash -l -c "bash $(Quote-Bash $script) $argline"
exit $LASTEXITCODE
