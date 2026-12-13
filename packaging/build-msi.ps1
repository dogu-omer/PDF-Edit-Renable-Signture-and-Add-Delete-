$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$payload = Join-Path $root 'native-build\OD-PDF-Studio'
if (!(Test-Path (Join-Path $payload 'OD-PDF-Studio.exe'))) { throw 'Native bundle missing' }
$tools = Join-Path $root 'build\wix-tools'
dotnet tool install wix --version 5.0.2 --tool-path $tools
if ($LASTEXITCODE) { throw 'WiX installation failed' }
$msi = Join-Path $root 'native-dist\OD-PDF-Studio-5.1.0-windows-x64.msi'
& (Join-Path $tools 'wix.exe') build -arch x64 -bindpath "Payload=$payload" -o $msi (Join-Path $root 'packaging\windows.wxs')
if ($LASTEXITCODE -or !(Test-Path $msi)) { throw 'MSI build failed' }
# Install to a temporary folder; verify actual installed executable and uninstall.
$target = Join-Path $env:RUNNER_TEMP 'OD-PDF-Studio-msi-test'
$log = Join-Path $env:RUNNER_TEMP 'od-pdf-msi-install.log'
$p = Start-Process msiexec.exe -ArgumentList "/i `"$msi`" /qn /norestart INSTALLFOLDER=`"$target`" /L*v `"$log`"" -Wait -PassThru
if ($p.ExitCode -ne 0) { Get-Content $log -Tail 70; throw "MSI install failed: $($p.ExitCode)" }
try {
  $app = Join-Path $target 'OD-PDF-Studio.exe'
  if (!(Test-Path $app)) { throw 'MSI did not install executable' }
  $smoke = Start-Process $app -ArgumentList '--smoke-test' -Wait -PassThru
  if ($smoke.ExitCode -ne 0) { throw "MSI smoke failed: $($smoke.ExitCode)" }
} finally {
  $uninstall = Start-Process msiexec.exe -ArgumentList "/x `"$msi`" /qn /norestart" -Wait -PassThru
  if ($uninstall.ExitCode -ne 0) { throw "MSI uninstall failed: $($uninstall.ExitCode)" }
}
Get-ChildItem native-dist -File | Where-Object Name -ne 'SHA256SUMS' | Sort-Object Name | ForEach-Object { "$((Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant())  $($_.Name)" } | Set-Content native-dist/SHA256SUMS -Encoding ascii
