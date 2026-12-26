# Dung ban thu va mo tren may. -Full: cat file nang de choi du 5 game Unity (khong can R2).
param([switch]$Full, [switch]$Lan, [int]$Port = 8787)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$buildArgs = @("$here\build.py")
if ($Full) { $buildArgs += "--split" }
python @buildArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Start-Process "http://localhost:$Port/"
$serveArgs = @("$here\serve.py", "--port", $Port)
if ($Lan) { $serveArgs += "--lan" }
python @serveArgs
