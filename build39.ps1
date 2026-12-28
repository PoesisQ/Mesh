$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if(Test-Path -LiteralPath 'dist/Mesh-3.21.1'){throw 'The folder dist/Mesh-3.21.1 already exists. Choose a clean checkout or move the previous output.'}
$py=if($env:MESH_BUILD_PY){$env:MESH_BUILD_PY}else{(Resolve-Path -LiteralPath '.runtime/env/Scripts/python.exe').Path}
$env:PYTHONPATH=(Resolve-Path src).Path+';'+(Join-Path $PWD '.runtime/ws')
$env:PYTHONUTF8='1'
New-Item -ItemType Directory -Path '.runtime/ws' -Force|Out-Null
$ErrorActionPreference='Stop'
$wvdir=Join-Path $PWD '.runtime/webview2'
$nupkg=Join-Path $PWD '.runtime/wv.zip'
if(!(Test-Path -LiteralPath $wvdir)){
 curl.exe -fLsS --retry 3 --max-time 80 "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4402.50/microsoft.web.webview2.1.0.4402.50.nupkg" -o $nupkg
 if($LASTEXITCODE){throw 'WebView2 SDK'}
 if((Get-FileHash -LiteralPath $nupkg).Hash -ne 'CE932A5FC2E49A050839434EEC3D31F8FF0B7CB8E2FFCC79CB541B256F4B1F2B'){throw 'Unexpected SDK digest'}
 Expand-Archive -LiteralPath $nupkg -DestinationPath $wvdir
}

$ErrorActionPreference='Stop'
$fw='C:\Windows\Microsoft.NET\Framework64\v4.0.30319'
New-Item -ItemType Directory -Force '.runtime/build34/app'|Out-Null
& "$fw/csc.exe" /nologo /target:exe /platform:x64 /win32icon:brand/FAM.ico /out:.runtime/build34/app/Mesh-Window.exe "/r:$fw/WPF/UIAutomationClient.dll" "/r:$fw/WPF/UIAutomationTypes.dll" "/r:$fw/WPF/WindowsBase.dll" /codepage:65001 launch\FAMWindow.cs launch\Version.cs
if($LASTEXITCODE){throw 'compile Window'}
& "$fw/csc.exe" /nologo /codepage:65001 /target:exe /r:System.Web.Extensions.dll /win32icon:brand/FAM.ico /out:.runtime/build34/app/Mesh-Hook.exe launch\FAMHook.cs launch\Version.cs
if($LASTEXITCODE){throw 'compile hook'}
$app=Join-Path $PWD '.runtime/build34/app'
$wv=Join-Path $PWD '.runtime/webview2'
Copy-Item -LiteralPath brand/FAM.ico -Destination "$app/Mesh.ico" -Force
foreach($type in @('WinForms','Core')){Copy-Item -LiteralPath "$wv/lib/net462/Microsoft.Web.WebView2.$type.dll" -Destination $app -Force}
Copy-Item -LiteralPath "$wv/runtimes/win-x64/native/WebView2Loader.dll" -Destination $app -Force
foreach($file in @("LICENSE","NOTICE")){Copy-Item -LiteralPath "$wv/$file.txt" -Destination "$app/WebView2-$file.txt" -Force}
foreach($name in @("Start","Check")){
 $outName=if($name -eq "Start"){"Mesh.exe"}else{"Mesh-Check.exe"}
 $flags=@();if($name -eq 'Check'){$flags=@('/define:QA')}
 & "$fw/csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 /win32icon:brand/FAM.ico /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:Microsoft.CSharp.dll /r:System.Web.Extensions.dll "/r:$app/Microsoft.Web.WebView2.WinForms.dll" "/r:$app/Microsoft.Web.WebView2.Core.dll" "/out:$app/$outName" @flags launch\FAMStart.cs launch\Version.cs
 if($LASTEXITCODE){throw 'compile shell'}
}
$ErrorActionPreference='Stop'
$p=Join-Path $PWD '.runtime/build34'
New-Item -ItemType Directory "$p/app" -Force|Out-Null
& $py -B -m PyInstaller --noconfirm --log-level WARN --onefile --console --noupx --icon "$($PWD.Path)/brand/FAM.ico" --name Mesh-Core --paths src --copy-metadata pillow --paths .runtime/ws --add-data "$($PWD.Path)/src/web:web" --add-data "$($PWD.Path)/src/mesh-release.pub:." --exclude-module numpy --exclude-module IPython --exclude-module scipy --exclude-module playwright --distpath "$p/app" --workpath "$p/intermediate" --specpath $p src/main.py *> .runtime/mesh-build.txt
if($LASTEXITCODE){Get-Content .runtime/mesh-build.txt -Tail 8;throw 'build failed'}
Get-Item "$p/app/Mesh-Core.exe"|Select-Object Length,Name
$ErrorActionPreference='Stop'
$parent=Join-Path $PWD 'dist'
if(!(Test-Path -LiteralPath $parent)){New-Item -ItemType Directory -Path $parent|Out-Null}
$dest=Join-Path $parent 'Mesh-3.21.1'
if(!(Test-Path -LiteralPath $dest)){New-Item -ItemType Directory -Path $dest|Out-Null}
foreach($f in @('Mesh-Guide.mp4','Mesh-Guide.srt')){
 Copy-Item -LiteralPath "media/$f" -Destination $dest -Force
}
Copy-Item -LiteralPath 'THIRD_PARTY.md' -Destination $dest
& $py -B tools/notices.py "$dest/Runtime-Licenses.txt"
if($LASTEXITCODE){throw 'Notices'}
Copy-Item -LiteralPath 'docs/images/android.png' -Destination "$dest/android.png"
foreach($folder in @('extension','web-control')){
  $p=Join-Path $dest $folder
  New-Item -ItemType Directory -Force -Path $p|Out-Null
  Get-ChildItem -LiteralPath $folder -File |Where-Object Extension -in '.js','.html','.json','.png' | ForEach-Object{Copy-Item -LiteralPath $_.FullName -Destination $p -Force}
}
foreach($f in @('日常使用.md','协作组.md','网页收发.md','第一次连接.html','助手接入.md')){Copy-Item -LiteralPath "docs/$f" -Destination $dest -Force}
foreach($f in @('WebView2-NOTICE.txt','WebView2-LICENSE.txt','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll','Mesh.ico','Mesh-Window.exe','Mesh-Core.exe','Mesh-Hook.exe','Mesh.exe')){
 if(!(Test-Path -LiteralPath "$dest/$f") -or ((Get-FileHash -LiteralPath ".runtime/build34/app/$f").Hash -ne (Get-FileHash -LiteralPath "$dest/$f").Hash)){
  Copy-Item -LiteralPath ".runtime/build34/app/$f" -Destination $dest -Force
 }
}

Set-Content -LiteralPath "$dest/Start-Mesh.cmd" -Value '@echo off','start "" "%~dp0Mesh.exe"' -Encoding ascii
$ErrorActionPreference='Stop'
$dest=(Resolve-Path 'dist/Mesh-3.21.1').Path
$fw='C:\Windows\Microsoft.NET\Framework64\v4.0.30319'
@'
import json,hashlib,zipfile
from pathlib import Path
p=Path('dist/Mesh-3.21.1')
checks={}
with zipfile.ZipFile('.runtime/payload395.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for x in sorted(p.rglob('*')):
    if not x.is_file() or x.name=='Mesh-Connect.exe':continue
    name=x.relative_to(p).as_posix()
    assert not x.is_symlink() and x.suffix in {'.mp4','.srt','.ico','.txt','.md','.html','.js','.png','.json','.exe','.cmd','.dll'} and len(x.relative_to(p).parts)<=2
    assert not x.name.startswith('.') and name.split('/')[0] in {'extension','web-control',x.name}
    data=x.read_bytes()
    checks[name]=hashlib.sha256(data).hexdigest()
    z.writestr(name,data)
Path('.runtime/connect-files.json').write_text(json.dumps(checks))
print('payload',len(checks))
'@ | & $py -B -
if($LASTEXITCODE){throw 'payload'}
& "$fw/csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 /r:System.IO.Compression.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:Microsoft.CSharp.dll /win32icon:brand/FAM.ico /resource:.runtime/payload395.zip,kiwi /out:.runtime/build34/app/Mesh-Connect.exe /resource:docs/images/android.png,android /resource:brand/FAM.png,brand /r:System.Web.Extensions.dll launch\Kiwi.cs launch\Setup.cs launch\Remove.cs launch\Version.cs
if($LASTEXITCODE){throw 'installer'}
Copy-Item -LiteralPath '.runtime/build34/app/Mesh-Connect.exe' -Destination $dest -Force
Copy-Item -LiteralPath '.runtime/build34/app/Mesh-Connect.exe' -Destination 'dist/Mesh-3.21.1.exe' -Force
Get-Item 'dist/Mesh-3.21.1.exe'|Select-Object Name,Length
