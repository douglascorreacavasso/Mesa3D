$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
$base=Join-Path $env:LOCALAPPDATA 'Programs\Mesa3D'
if([Windows.Forms.MessageBox]::Show('Remover Mesa 3D? Seus dados e o Python local serao preservados. Feche a aplicacao primeiro.','Mesa 3D','YesNo','Question') -ne 'Yes'){exit}
try{$r=Invoke-WebRequest 'http://127.0.0.1:8862/api/estado' -UseBasicParsing -TimeoutSec 2;if($r.StatusCode -eq 200){[Windows.Forms.MessageBox]::Show('Feche o servidor antes de desinstalar.','Mesa 3D')|Out-Null;exit}}catch{}
foreach($dir in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){if($dir){Remove-Item (Join-Path $dir 'Mesa 3D.lnk'),(Join-Path $dir 'Mesa 3D (navegador).lnk') -ErrorAction SilentlyContinue}}
Remove-Item 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Mesa3D' -Recurse -Force -ErrorAction SilentlyContinue
Set-Location $env:TEMP
Remove-Item -LiteralPath $base -Recurse -Force
