# Compile the production installer with a disposable profile, local shortcuts
# and an isolated test key. No normal Mesh executable or service is started.
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$homeRoot=(Get-Location).Path
$runId=[guid]::NewGuid().ToString('N')
$scratch=Join-Path $homeRoot ".runtime\setup-$runId"
New-Item -ItemType Directory -Path $scratch | Out-Null
$env:MESH_QA_PATH=$scratch
$framework=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$code=@'
partial class Kiwi {
    static string QAFolder(Environment.SpecialFolder f){
        string path=Path.Combine(Environment.GetEnvironmentVariable("MESH_QA_PATH"),f.ToString());
        Directory.CreateDirectory(path);
        return path;
    }
    static void Verify(bool condition){if(!condition)throw new Exception("check failed");}
    public static int Smoke(string[] args){
        try {
            if(args.Length==1){
                Root=SourceDir;
                Verify(InstalledHere());
                return Uninstall();
            }
            Verify(ValidRoot(Root)&&Root.StartsWith(Environment.GetEnvironmentVariable("MESH_QA_PATH")));
            Verify(Boot(false)==0);
            Verify(File.Exists(Link)&&File.Exists(Shortcut(Environment.SpecialFolder.Programs)));
            Verify(File.Exists(Target("Mesh-Core.exe"))&&File.Exists(Target("web-control/runner.js")));
            Verify(Unchanged().Count>37);
            Verify(Boot(false)==0);
            string keep=Path.Combine(ParentDir,"Mesh","keep.dat");Directory.CreateDirectory(Path.GetDirectoryName(keep));
            File.WriteAllText(keep,"retained");
            File.AppendAllText(Target("Start-Mesh.cmd"),"REM test change");
            File.WriteAllText(Target("extra.md"),"user note");
            var child=Process.Start(new ProcessStartInfo(Target("Mesh-Connect.exe"),"remove-test"){UseShellExecute=false,CreateNoWindow=true});
            Verify(child.WaitForExit(45000)&&child.ExitCode==0);
            Verify(!File.Exists(Link)&&!File.Exists(Shortcut(Environment.SpecialFolder.Programs)));
            Verify(File.Exists(Target("Start-Mesh.cmd"))&&File.Exists(Target("extra.md")));
            Verify(!File.Exists(Target("Mesh-Core.exe"))&&!File.Exists(Target("Mesh-Connect.exe")));
            Verify(File.ReadAllText(keep)=="retained");
            Verify(Microsoft.Win32.Registry.CurrentUser.OpenSubKey(RegistryName)==null);
            return 0;
        }catch(Exception ex){File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("MESH_QA_PATH"),"error.txt"),ex.ToString());return 1;}
    }
}
'@
$files=@()
foreach($n in @("Kiwi","Remove","Setup","Version")){
    $s=[IO.File]::ReadAllText("$homeRoot\launch\$n.cs")
    $s=$s.Replace("Environment.GetFolderPath(","QAFolder(")
    $s=$s.Replace('Path.GetTempPath()', 'Environment.GetEnvironmentVariable("MESH_QA_PATH")')
    $s=$s.Replace('static int Main(string[] args)','static int SetupMain(string[] args)')
    $s=$s.Replace("Software\Microsoft\Windows\CurrentVersion\Uninstall\PoesisQ.Mesh.","Software\PoesisQ.Mesh.Test.$runId.")
    if($n -eq 'Kiwi'){
        $s=$s.Replace('static int SetupMain(string[] args){','static int Main(string[] args){return Smoke(args);} static int SetupMain(string[] args){')
        $s=$s.Replace('if(p.WaitForExit(5000)&&p.ExitCode==11)','if(p.WaitForExit(5000)&&p.ExitCode==11&&false)')
        $s+=$code
    }
    $f=Join-Path $scratch "$n.cs";[IO.File]::WriteAllText($f,$s);$files+=$f
}
& "$framework\csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 /r:System.IO.Compression.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:Microsoft.CSharp.dll /win32icon:brand/FAM.ico /resource:.runtime/payload395.zip,kiwi "/out:$scratch\SetupTest.exe" /resource:docs/images/android.png,android /resource:brand/FAM.png,brand /r:System.Web.Extensions.dll @files
if($LASTEXITCODE){throw "compile"}
$p=Start-Process -FilePath "$scratch\SetupTest.exe" -WorkingDirectory $scratch -PassThru -WindowStyle Hidden -Wait
if($p.ExitCode){Get-Content -LiteralPath "$scratch\error.txt" -Tail 12;throw "setup test"}
Write-Output "PASS install, repeat install, shortcuts, uninstall, preserved settings, changed files and extra files"
if((Resolve-Path -LiteralPath $scratch).Path -eq "$homeRoot\.runtime\setup-$runId" -and $runId -match '^[a-f0-9]{32}$'){
    Remove-Item -LiteralPath $scratch -Force -Recurse
}
