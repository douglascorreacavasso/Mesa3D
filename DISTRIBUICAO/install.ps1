param([string]$Payload,[string]$Work,[switch]$Silent)
$ErrorActionPreference='Stop'
# Reject missing setup inputs before opening UI or touching an existing installation.
if([string]::IsNullOrWhiteSpace($Payload) -or !(Test-Path -LiteralPath $Payload -PathType Leaf)){throw 'Pacote do instalador ausente ou invalido.'}
if([string]::IsNullOrWhiteSpace($Work) -or !(Test-Path -LiteralPath $Work -PathType Container)){throw 'Diretorio temporario do instalador ausente ou invalido.'}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$form=New-Object Windows.Forms.Form
$form.Text='Mesa 3D — Instalador';$form.Size=New-Object Drawing.Size(580,250);$form.StartPosition='CenterScreen';$form.BackColor=[Drawing.ColorTranslator]::FromHtml('#081525');$form.ForeColor=[Drawing.Color]::White;$form.ControlBox=$false
$label=New-Object Windows.Forms.Label;$label.Location=New-Object Drawing.Point(24,25);$label.Size=New-Object Drawing.Size(520,80);$label.Font=New-Object Drawing.Font('Segoe UI',12);$form.Controls.Add($label)
if($env:MESA3D_SETUP_EXE){try{$form.Icon=[Drawing.Icon]::ExtractAssociatedIcon($env:MESA3D_SETUP_EXE)}catch{}}
$bar=New-Object Windows.Forms.ProgressBar;$bar.Location=New-Object Drawing.Point(24,115);$bar.Size=New-Object Drawing.Size(520,24);$form.Controls.Add($bar)
function Step($n,$text){$script:phase=$text;Write-Output ('STEP '+$n+': '+$text);$bar.Value=$n;$label.Text=$text;$form.Refresh();[Windows.Forms.Application]::DoEvents()}
$base=Join-Path $env:LOCALAPPDATA 'Programs\Mesa3D';$data=Join-Path $env:LOCALAPPDATA 'Mesa3D';$runtime=Join-Path $data 'runtime';$stage=$base+'.stage-'+[Guid]::NewGuid().ToString('N');$backup=$base+'.previous-'+[Guid]::NewGuid().ToString('N');$reg='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Mesa3D';$swapped=$false;$hadOld=$false
# The pinned native wheels are verified for standard CPython x64 3.13 and 3.14.
function PythonOK($path){
 if(!$path -or !(Test-Path -LiteralPath $path -PathType Leaf)){return $false}
 try{
  & $path -c "import sys,sysconfig,ctypes,ssl,sqlite3;sys.exit(0 if sys.implementation.name=='cpython' and sys.version_info[:2] in ((3,13),(3,14)) and sysconfig.get_platform()=='win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED') else 1)" 2>$null | Out-Null
  return ($LASTEXITCODE -eq 0)
 }catch{return $false}
}
function FindPython {
 $candidates=@()
 $pointer=Join-Path $data 'python-path.txt'
 if(Test-Path -LiteralPath $pointer){$candidates+=((Get-Content -LiteralPath $pointer -Raw).Trim())}
 $candidates+=@((Join-Path $runtime 'python.exe'))
 foreach($name in @('python.exe','python3.exe')){
  $cmd=Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
  if($cmd -and $cmd.Source -notlike '*WindowsApps*'){
   try{$candidate=& $cmd.Source -c 'import sys;print(sys.executable)' 2>$null;if($LASTEXITCODE -eq 0){$candidates+=($candidate | Select-Object -Last 1)}}catch{}
  }
 }
 $launcher=Get-Command 'py.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
 if($launcher -and $launcher.Source -notlike '*WindowsApps*'){
  foreach($version in @('-3.13','-3.14')){
   try{$candidate=& $launcher.Source $version -c 'import sys;print(sys.executable)' 2>$null;if($LASTEXITCODE -eq 0){$candidates+=($candidate | Select-Object -Last 1)}}catch{}
  }
 }
 foreach($root in @('HKCU:\Software\Python\PythonCore','HKLM:\Software\Python\PythonCore','HKLM:\Software\WOW6432Node\Python\PythonCore')){
  foreach($key in @(Get-ChildItem $root -ErrorAction SilentlyContinue)){try{$item=Get-Item ($key.PSPath+'\InstallPath');$candidates+=($item.GetValue('ExecutablePath'));$dir=$item.GetValue('');if($dir){$candidates+=(Join-Path $dir 'python.exe')}}catch{}}
 }
 foreach($candidate in $candidates){if(PythonOK $candidate){return $candidate}}
 return $null
}
function LogPython($label,$path){
 Write-Output ($label+': '+$path)
 & $path -c "import sys,sysconfig;print(sys.executable,sys.version,sysconfig.get_platform(), 'GIL-disabled:', sysconfig.get_config_var('Py_GIL_DISABLED'))"
 if($LASTEXITCODE -ne 0){throw 'Falha ao identificar interpretador.'}
}
$mutex=[System.Threading.Mutex]::new($false,'Local\Mesa3DInstaller');$locked=$false
try{
 try{$locked=$mutex.WaitOne(0)}catch [System.Threading.AbandonedMutexException]{$locked=$true};if(!$locked){throw 'Outro instalador Mesa 3D esta em execucao.'}
 if(!$Silent){$form.Show()};Step 5 'Verificando instalacao existente e compatibilidade...';if(![Environment]::Is64BitOperatingSystem){throw 'Este instalador exige Windows x64.'};if([Environment]::OSVersion.Version.Major -lt 10){throw 'Requer Windows 10 ou superior.'}
 if((Test-Path $base) -and !$Silent){if([Windows.Forms.MessageBox]::Show('Mesa 3D ja instalado. Atualizar ou reparar mantendo seus dados?','Mesa 3D','YesNo','Question') -ne 'Yes'){exit 0}}
 # Do not interrupt an active printer or server.
 $tcp=New-Object Net.Sockets.TcpClient;$busy=$false;try{$async=$tcp.BeginConnect('127.0.0.1',8862,$null,$null);if($async.AsyncWaitHandle.WaitOne(750)){try{$tcp.EndConnect($async);$busy=$true}catch{}}}finally{$tcp.Dispose()};if($busy){throw 'Porta 8862 ocupada. No Mesa 3D aberto, use Encerrar servidor apos desconectar a impressora.'}
 New-Item -ItemType Directory -Force -Path $data,(Split-Path $base) | Out-Null
 Step 15 'Verificando Python e bibliotecas locais...';$py=FindPython
 if(!$py){
  if(Test-Path -LiteralPath $runtime){$runtime=Join-Path $data ('runtime-3.13-'+[Guid]::NewGuid().ToString('N'))}
  $py=Join-Path $runtime 'python.exe'
  Step 25 'Procurando instalador Python oficial local...';$installer=Join-Path $Work 'python-setup.exe';$offline=Join-Path (Split-Path $env:MESA3D_SETUP_EXE) 'python-3.13.17-amd64.exe'
  if(Test-Path -LiteralPath $offline){Copy-Item -LiteralPath $offline -Destination $installer}else{Step 25 'Baixando Python oficial (internet necessaria)...';[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe' -OutFile $installer -TimeoutSec 120}
  $hash=(Get-FileHash -Algorithm SHA256 -LiteralPath $installer).Hash;if($hash -ne '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190'){throw 'Checksum do Python invalido.'};$sig=Get-AuthenticodeSignature -FilePath $installer;if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation'){throw 'Assinatura do Python nao validada.'}
  Step 40 'Instalando o interpretador e a biblioteca padrao...';$p=Start-Process -FilePath $installer -ArgumentList @('/quiet','InstallAllUsers=0',('TargetDir="'+$runtime+'"'),'PrependPath=0','Include_launcher=0','Include_test=0','Include_pip=1','Include_tcltk=0','Include_doc=0','Shortcuts=0','/log',('"'+(Join-Path $data 'python-installer.log')+'"')) -Wait -PassThru
  if($p.ExitCode -notin @(0,3010)){throw ('Falha no instalador Python: '+$p.ExitCode)};if(!(PythonOK $py)){throw 'Python nao passou na verificacao.'}
 }
 LogPython 'Python base selecionado' $py
 Step 60 'Extraindo arquivos, interface e motores...';Expand-Archive -LiteralPath $Payload -DestinationPath $stage -Force
 if(!(Test-Path (Join-Path $stage 'Mesa3D.exe'))){throw 'Pacote invalido.'}
 $env:MESA3D_DATA=Join-Path $Work 'preflight-data';& $py -X utf8 (Join-Path $stage 'PROGRAMA\startup.py') --check;if($LASTEXITCODE -ne 0){throw 'Teste de dependencias falhou. Consulte o log.'};$env:MESA3D_DATA=$data
 Step 65 'Preparando ambiente Python isolado e dependencias obrigatorias...'
 $venv=Join-Path $data 'app-env';$venvpy=Join-Path $venv 'Scripts\python.exe'
 if((Test-Path -LiteralPath $venv) -and !(PythonOK $venvpy)){
  $venv=Join-Path $data ('app-env-compat-'+[Guid]::NewGuid().ToString('N'))
  $venvpy=Join-Path $venv 'Scripts\python.exe'
 }
 if(!(PythonOK $venvpy)){
  & $py -m venv $venv
  if($LASTEXITCODE -ne 0){throw 'Falha ao criar ambiente isolado.'}
 }
 if(!(PythonOK $venvpy)){throw 'Interpretador isolado indisponivel.'}
 $py=$venvpy
 LogPython 'Python isolado selecionado' $py
 $source=Split-Path $env:MESA3D_SETUP_EXE
 $wheelhouse=Join-Path $source 'wheelhouse'
 function InvokeInstallerPython([string[]]$arguments){
  # A native program can report warnings on stderr. Windows PowerShell 5.1 can
  # raise NativeCommandError even for benign stderr; actual exit code is decisive.
  $previous=$ErrorActionPreference
  try{$ErrorActionPreference='Continue'; & $py @arguments; $code=$LASTEXITCODE}
  finally{$ErrorActionPreference=$previous}
  if($code -ne 0){throw ('Python encerrou com codigo '+$code)}
 }
 InvokeInstallerPython @('-m','ensurepip','--upgrade')
 Step 67 'Instalando dependencias obrigatorias dos motores e da janela...'
 $pipArgs=@('-m','pip','--disable-pip-version-check','--timeout','30','--retries','2','install','--only-binary=:all:')
 if(Test-Path -LiteralPath $wheelhouse){$pipArgs+=@('--no-index','--find-links',$wheelhouse)}
 else{$pipArgs+=@('--no-binary=proxy-tools')}
 $packages=@('shapely==2.1.2','numpy==2.4.3','scipy==1.17.1','opencv-python-headless==4.13.0.92','scikit-image==0.26.0','proxy-tools==0.1.0','pywebview==6.2.1')
 if($env:MESA3D_ENABLE_CANDIDATE_SLICERS -eq '1'){$packages+=@('pefile==2024.8.26')}
 # Idempotent install first; no failed import is used as control flow.
 InvokeInstallerPython ($pipArgs+$packages)
 InvokeInstallerPython @('-m','pip','check')
 & $py -c "import sys;sys.path.insert(0,sys.argv[1]);import embedded_scan as s;import prusa_local as p; a=s.status();assert a['scan3d'] and a['scan3d_foto'] and a['scan3d_video'],a;assert p.engine_info()['embutido'],p.engine_info()" (Join-Path $stage 'PROGRAMA')
 if($LASTEXITCODE -ne 0){throw 'Motores incorporados indisponiveis. A instalacao anterior sera preservada.'}
 if($env:MESA3D_ENABLE_CANDIDATE_SLICERS -eq '1'){
  Step 67 'Materializando Orca e Cura internos e verificando os dois motores...'
  $programDir=Join-Path $stage 'PROGRAMA'
  $marker=Join-Path $programDir '.mesa3d-candidate-setup-stage'
  [IO.File]::WriteAllText($marker,'Mesa3D candidate setup stage v1',(New-Object Text.UTF8Encoding($false)))
  try{
   $slicerArgs=@('-X','utf8',(Join-Path $programDir 'setup_slicer_components.py'),'--program-root',$programDir)
   if($env:MESA3D_COMPONENT_STAGE_DIR){$slicerArgs+=@('--work-root',$env:MESA3D_COMPONENT_STAGE_DIR)}
   & $py @slicerArgs
   if($LASTEXITCODE -ne 0){throw 'Os dois motores internos candidatos sao obrigatorios. A versao anterior sera preservada.'}
   & $py -X utf8 (Join-Path $programDir 'setup_slicer_components.py') --program-root $programDir --verify-only
   if($LASTEXITCODE -ne 0){throw 'Verificacao final dos motores internos falhou. Instalacao anterior preservada.'}
  }finally{Remove-Item -LiteralPath $marker -ErrorAction SilentlyContinue}
 }
 Step 70 'Verificando janela nativa e WebView2...'
 $desktop=Join-Path $stage 'PROGRAMA\desktop_windows.py';$nativeOK=$false
 try{
  & $py -c "import sys;sys.path.insert(0,sys.argv[1]);import desktop_windows as d;sys.exit(0 if d.runtime_available() else 1)" (Split-Path $desktop)
  if($LASTEXITCODE -ne 0){
   $wv=Join-Path $Work 'webview2.exe';$localWV=Join-Path $source 'MicrosoftEdgeWebView2RuntimeInstallerX64.exe'
   if(Test-Path -LiteralPath $localWV){Copy-Item -LiteralPath $localWV -Destination $wv}else{[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;Invoke-WebRequest -UseBasicParsing -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $wv -TimeoutSec 90}
   $sig=Get-AuthenticodeSignature -FilePath $wv;if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Microsoft Corporation'){throw 'Assinatura WebView2 invalida.'}
   $proc=Start-Process -FilePath $wv -ArgumentList '/silent','/install' -Wait -PassThru
   if($proc.ExitCode -notin @(0,3010)){throw ('Falha WebView2: '+$proc.ExitCode)}
  }
  InvokeInstallerPython @('-c',"import webview,clr,importlib.metadata as m;assert m.version('pywebview')=='6.2.1'")
  $guiPython=Join-Path (Split-Path $py) 'pythonw.exe'
  if(!(Test-Path -LiteralPath $guiPython -PathType Leaf)){throw 'pythonw.exe ausente no ambiente da aplicação.'}
  & $py $desktop --check;$nativeOK=($LASTEXITCODE -eq 0)
 }catch{$nativeOK=$false;Write-Warning $_.Exception.Message}
 if(!$nativeOK){throw 'Janela nativa nao passou na verificacao. Instalacao interrompida antes de substituir a versao anterior; consulte o log.'}
 Step 75 'Instalando arquivos do programa...';if(Test-Path $base){Move-Item -LiteralPath $base -Destination $backup;$hadOld=$true};Move-Item -LiteralPath $stage -Destination $base;$swapped=$true
 Step 85 'Criando atalhos e registro de aplicativos...';try{$exe=Join-Path $base 'Mesa3D.exe';[IO.File]::WriteAllText((Join-Path $data 'python-path.txt'),$py,(New-Object Text.UTF8Encoding($false)));$shell=New-Object -ComObject WScript.Shell
 foreach($dir in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){if($dir){New-Item -ItemType Directory -Path $dir -Force | Out-Null;$lnk=$shell.CreateShortcut((Join-Path $dir 'Mesa 3D.lnk'));$lnk.TargetPath=$exe;$lnk.WorkingDirectory=$base;$lnk.IconLocation=$exe+',0';$lnk.Save();if($dir -eq [Environment]::GetFolderPath('Programs')){$legacy=$shell.CreateShortcut((Join-Path $dir 'Mesa 3D (navegador).lnk'));$legacy.TargetPath=$exe;$legacy.Arguments='--browser';$legacy.WorkingDirectory=$base;$legacy.IconLocation=$exe+',0';$legacy.Save()}}}
 New-Item $reg -Force|Out-Null;$uninstall='powershell.exe -NoProfile -ExecutionPolicy Bypass -File "'+(Join-Path $base 'uninstall.ps1')+'"';@{DisplayName='Mesa 3D';DisplayVersion='3.3B';Publisher='Douglas';InstallLocation=$base;DisplayIcon=$exe;UninstallString=$uninstall}.GetEnumerator()|ForEach-Object{New-ItemProperty $reg -Name $_.Key -Value $_.Value -PropertyType String -Force|Out-Null}
 }catch{Write-Warning ('Atalhos/registro: '+$_.Exception.Message)}
 # Keep backup until the new installation has been tested by the user.
 Step 100 'Instalacao concluida!';$form.Close();if(!$Silent -and [Windows.Forms.MessageBox]::Show('Mesa 3D instalado. Abrir agora?','Mesa 3D','YesNo','Information') -eq 'Yes'){try{Start-Process $exe}catch{Write-Warning ('Abertura: '+$_.Exception.Message)}}
}catch{if($swapped -and (Test-Path $base)){Remove-Item -LiteralPath $base -Recurse -Force -ErrorAction SilentlyContinue};if($hadOld -and (Test-Path $backup)){Move-Item -LiteralPath $backup -Destination $base -ErrorAction SilentlyContinue};$detail=('Etapa: '+$script:phase+' | '+$_.Exception.Message+' | '+$_.ScriptStackTrace);Write-Output $detail;$form.Close();exit 1}finally{if(Test-Path -LiteralPath $stage){Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue};if($locked){$mutex.ReleaseMutex()};$mutex.Dispose();$form.Dispose()}
