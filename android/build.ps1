param($sdk=(Join-Path $env:LOCALAPPDATA 'FAM/AndroidSDK'),$sign=(Join-Path $env:LOCALAPPDATA 'FAM/AndroidSigning'))
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force -Path (Join-Path (Split-Path $PSScriptRoot) 'dist') |Out-Null
Set-Location (Split-Path $PSScriptRoot)
$bt="$sdk/build-tools/android-16";$lib="$sdk/platforms/android-36/android.jar"
if(!(Test-Path "$bt/aapt2.exe")){$bt="$sdk/build-tools/36.0.0"}
if((Get-FileHash -LiteralPath "$sdk/zxing.jar").Hash -ne '8D8064C1636FDAEF7189DD9055C7D59950A8940A12F2293956446EC3C109FD82'){throw 'Need ZXing Core 3.5.3'}
$out=(Join-Path $PWD ('.runtime/android/'+[Guid]::NewGuid().ToString('N').Substring(0,8)))
foreach($f in @('res/drawable-nodpi','assets','classes','dex')){New-Item -ItemType Directory -Force "$out/$f"|Out-Null}
Copy-Item android/res/* "$out/res" -Recurse -Force
Copy-Item src/web/icon512.png "$out/res/drawable-nodpi/kiwi.png"
Copy-Item brand/kiwi_splash.png "$out/res/drawable-nodpi/kiwi_splash.png"
Copy-Item src/web/* "$out/assets"
Copy-Item src/mesh-release.pub "$out/assets/mesh-release.pub"
Copy-Item android/android39.js,android/LICENSE-ZXing.txt "$out/assets"
$html=[IO.File]::ReadAllText("$out/assets/index.html").Replace('<script src="/flow.js">','<script src="/android39.js"></script><script src="/flow.js">')
[IO.File]::WriteAllText("$out/assets/index.html",$html)
& "$bt/aapt2.exe" compile --dir "$out/res" -o "$out/res.zip"
if($LASTEXITCODE){throw 'aapt compile'}
& "$bt/aapt2.exe" link -I $lib --manifest android/AndroidManifest.xml --java "$out/gen" -A "$out/assets" --auto-add-overlay -o "$out/kiwi.apk" "$out/res.zip"
if($LASTEXITCODE){throw 'aapt link'}
& javac -encoding UTF-8 -source 8 -target 8 -classpath "$lib;$sdk/zxing.jar" -d "$out/classes" android/Kiwi.java android/Finder.java android/Upgrade314.java "$out/gen/dev/meshdesk/kiwi/R.java"
if($LASTEXITCODE){throw 'java'}
& jar cf "$out/code.jar" -C "$out/classes" .
if($LASTEXITCODE){throw 'jar'}
& java -cp "$bt/lib/d8.jar" com.android.tools.r8.D8 --lib $lib --min-api 26 --output "$out/dex" "$out/code.jar" "$sdk/zxing.jar"
if($LASTEXITCODE){throw 'dex'}
& jar uf "$out/kiwi.apk" -C "$out/dex" classes.dex
if($LASTEXITCODE){throw 'jar dex'}
& "$bt/zipalign.exe" -f -P 16 4 "$out/kiwi.apk" "$out/aligned.apk"
if($LASTEXITCODE){throw 'align'}
[void](New-Item -ItemType Directory -Force -Path $sign)
$ks=Join-Path $sign 'Kiwi.p12';$pw=Join-Path $sign 'Kiwi.dpapi'
try{
 if(!(Test-Path -LiteralPath $pw)){
   if(Test-Path -LiteralPath $ks){throw 'Restore original signing credentials'}
   $buf=New-Object byte[] 42
   [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
   ConvertTo-SecureString ([Convert]::ToBase64String($buf)) -AsPlainText -Force |ConvertFrom-SecureString|Set-Content -Encoding ascii -LiteralPath $pw
 }
 $private=(Get-Content -LiteralPath $pw | ConvertTo-SecureString)
 $env:KIWI_SIGN39=[Net.NetworkCredential]::new('',$private).Password
 if(!(Test-Path -LiteralPath $ks)){
   & keytool -genkeypair -keystore $ks -storetype PKCS12 -alias kiwi -keyalg RSA -keysize 3072 -sigalg SHA256withRSA -validity 11000 -dname 'CN=Kiwi, O=FAM' -storepass:env KIWI_SIGN39 -keypass:env KIWI_SIGN39 -noprompt
   if($LASTEXITCODE){throw 'keytool'}
 }
 & java -jar "$bt/lib/apksigner.jar" sign --ks $ks --ks-key-alias kiwi --ks-pass env:KIWI_SIGN39 --key-pass env:KIWI_SIGN39 --out "$out/signed.apk" "$out/aligned.apk"
 if($LASTEXITCODE){throw 'signing failed'}
}finally{Remove-Item Env:KIWI_SIGN39 -ErrorAction SilentlyContinue}
& java -jar "$bt/lib/apksigner.jar" verify --verbose --print-certs "$out/signed.apk"
if($LASTEXITCODE){throw 'signature'}
Copy-Item -LiteralPath "$out/signed.apk" -Destination dist/Mesh-3.15.4.apk -Force
Get-FileHash dist/Mesh-3.15.4.apk
