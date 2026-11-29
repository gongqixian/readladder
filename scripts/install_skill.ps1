# Install ReadLadder as a DSH / compatible agent skill (copies SKILL.md into the skills root).
param([string]$SkillsRoot = "$env:USERPROFILE\.dsh\skills")
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dst = Join-Path $SkillsRoot "readladder"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item (Join-Path $here "SKILL.md") (Join-Path $dst "SKILL.md") -Force
$py = Join-Path $env:USERPROFILE ".dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$py | Set-Content (Join-Path $dst "python_path.txt") -Encoding ASCII
Write-Host "skill installed -> $dst"
Write-Host "python for the MCP server -> $py"
Write-Host "register the MCP server: $py -m readladder.mcp_server  (cwd: $here)"
