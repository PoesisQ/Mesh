using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Diagnostics;
using System.Threading;
using System.Collections.Generic;
using Microsoft.Win32;
using System.Web.Script.Serialization;

partial class Kiwi {
    const string UninstallBase=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\PoesisQ.Mesh.";
    static string ParentDir {get{return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FAM");}}
    static string RegistryName {get{return UninstallBase+Path.GetFileName(Root);}}
    static bool Match(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
    static bool ValidRoot(string path){
        if(String.IsNullOrEmpty(path)||!Match(Path.GetDirectoryName(path),ParentDir))return false;
        string name=Path.GetFileName(path);
        string prefix="Mesh-"+VersionLabel;
        return Match(name,prefix)||(name.StartsWith(prefix+"-",StringComparison.OrdinalIgnoreCase)
            &&System.Text.RegularExpressions.Regex.IsMatch(name.Substring(prefix.Length+1),@"\A[0-9A-F]{10}\z"));
    }
    static bool InstalledHere(){return ValidRoot(SourceDir)&&Match(Path.GetFileName(Source),"Mesh-Connect.exe");}
    static void GuardRoot(){
        foreach(string d in new[]{Root,Path.GetDirectoryName(Root)})
            if(Directory.Exists(d)&&(File.GetAttributes(d)&FileAttributes.ReparsePoint)!=0)throw new IOException("link");
    }
    static string Shortcut(Environment.SpecialFolder where){return Path.Combine(Environment.GetFolderPath(where),"Mesh.lnk");}
    static void Register(string app){
        if(!ValidRoot(Root))throw new IOException();
        using(var reg=Registry.CurrentUser.CreateSubKey(RegistryName)){
            reg.SetValue("DisplayName","Mesh "+VersionLabel);
            reg.SetValue("DisplayIcon",Target("Mesh.exe")+",0");
            reg.SetValue("DisplayVersion",VersionLabel);
            reg.SetValue("Publisher","PoesisQ");
            reg.SetValue("InstallLocation",Root);
            reg.SetValue("URLInfoAbout","https://github.com/PoesisQ/Mesh");
            reg.SetValue("UninstallString","\""+Target("Mesh-Connect.exe")+"\" --uninstall");
            reg.SetValue("NoModify",1,RegistryValueKind.DWord);
            reg.SetValue("NoRepair",1,RegistryValueKind.DWord);
            reg.SetValue("EstimatedSize",InstalledKiB(),RegistryValueKind.DWord);
        }
        try{
            string path=Shortcut(Environment.SpecialFolder.Programs);
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic link=shell.CreateShortcut(path);
            if(!File.Exists(path)||Match(Path.GetFileName((string)link.TargetPath),"Mesh.exe")){
                link.TargetPath=app;link.WorkingDirectory=Root;link.IconLocation=Target("Mesh.ico")+",0";
                link.Arguments=""; link.Description="Mesh "+VersionLabel; link.Save();
            }
        }catch{}
    }
    static int InstalledKiB(){
        long bytes=new FileInfo(Source).Length;
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("kiwi"))
        using(var archive=new ZipArchive(stream,ZipArchiveMode.Read))
            foreach(var item in archive.Entries)bytes+=item.Length;
        return (int)((bytes+1023)/1024);
    }
    // The payload itself is the removal manifest. Never recursively delete a directory.
    static List<string> Unchanged(){
        var result=new List<string>();
        GuardRoot();
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("kiwi"))
        using(var archive=new ZipArchive(stream,ZipArchiveMode.Read)){
            foreach(var item in archive.Entries){
                string path=Target(item.FullName);
                if(!File.Exists(path))continue;
                if(((File.GetAttributes(Path.GetDirectoryName(path))|File.GetAttributes(path))&FileAttributes.ReparsePoint)!=0)continue;
                using(var data=item.Open())if(Hash(data)==Hash(path))result.Add(path);
            }
        }
        return result;
    }
    static void EmptyDirs(){
        foreach(string dir in new[]{Target("extension"),Target("web-control"),Root})
            try{if((File.GetAttributes(dir)&FileAttributes.ReparsePoint)==0)Directory.Delete(dir,false);}catch(IOException){}catch(UnauthorizedAccessException){}
    }
    static void CleanTest(){
        foreach(var path in Unchanged())File.Delete(path);
        if(File.Exists(Target("Mesh-Connect.exe"))&&Hash(Source)==Hash(Target("Mesh-Connect.exe")))File.Delete(Target("Mesh-Connect.exe"));
        EmptyDirs();
    }
    static void UnregisterBrowser(){
        string manifest=Path.Combine(ParentDir,"kiwi-native.json");
        if(!File.Exists(manifest)||(File.GetAttributes(manifest)&FileAttributes.ReparsePoint)!=0||new FileInfo(manifest).Length>16384)return;
        var data=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(manifest));
        if(!data.ContainsKey("path")||!Match(data["path"] as string,Target("Mesh-Core.exe")))return;
        foreach(string vendor in new[]{@"Google\Chrome",@"Microsoft\Edge"}){
            string path=@"Software\"+vendor+@"\NativeMessagingHosts\org.fam.kiwi";
            using(var reg=Registry.CurrentUser.OpenSubKey(path,true))
                if(reg!=null&&Match(reg.GetValue("") as string,manifest))reg.DeleteValue("",false);
        }
        File.Delete(manifest);
    }
    static int Uninstall(){
        if(!InstalledHere()||!Match(Root,SourceDir))return 4;
        foreach(string name in new[]{"Mesh","Mesh-Core","Mesh-Hook","Mesh-Window"}){
            foreach(var p in Process.GetProcessesByName(name))using(p){
                bool found=false;
                try{found=Match(Path.GetDirectoryName(p.MainModule.FileName),Root);}catch{}
                if(found)throw new IOException("running");
            }
        }
        bool first;
        using(var lease=new Mutex(true,@"Local\FAM.Kiwi.Setup392",out first)){
            if(!first)return 1;
            try{
                var list=Unchanged();
                // A newer desktop can still point to a trusted hook in this version.
                // Keep that binary while the owner has it registered.
                foreach(var config in new[]{
                    Path.Combine(Environment.GetEnvironmentVariable("CODEX_HOME")??Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)+@"\.codex","hooks.json"),
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),@".gemini\config\hooks.json")}){
                    if(File.Exists(config)&&File.ReadAllText(config).Replace(@"\\",@"\").IndexOf(Target("Mesh-Hook.exe"),StringComparison.OrdinalIgnoreCase)>=0)
                        list.Remove(Target("Mesh-Hook.exe"));
                }
                foreach(var path in list)try{
                    using(File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None)){}
                }catch(IOException){throw new IOException("running");}
                if(Progress!=null)Progress(50);
                foreach(var where in new[]{Environment.SpecialFolder.Startup,Environment.SpecialFolder.Programs,Environment.SpecialFolder.DesktopDirectory}){
                    string path=Shortcut(where);if(!File.Exists(path))continue;
                    dynamic w=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                    if(Match((string)w.CreateShortcut(path).TargetPath,Target("Mesh.exe")))File.Delete(path);
                }
                UnregisterBrowser();
                foreach(var path in list)File.Delete(path);
                if(Progress!=null)Progress(86);
                // Windows keeps the active EXE mapped until the window closes. Move
                // only this installer to the user's temp area for OS housekeeping.
                string temp=Path.Combine(Path.GetTempPath(),"Mesh-removed-"+Guid.NewGuid().ToString("N")+".tmp");
                if(!Match(Path.GetPathRoot(temp),Path.GetPathRoot(Source)))temp=Path.Combine(ParentDir,Path.GetFileName(temp));
                Directory.SetCurrentDirectory(ParentDir);
                File.Move(Source,temp);
                try{File.Delete(temp);}catch(IOException){}catch(UnauthorizedAccessException){}
                Registry.CurrentUser.DeleteSubKey(RegistryName,false);
                EmptyDirs();return 0;
            }finally{lease.ReleaseMutex();}
        }
    }
}
