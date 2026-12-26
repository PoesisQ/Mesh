// Current-user self-contained distribution. The executable and data live in different folders.
using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Drawing;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Runtime.InteropServices;
partial class Kiwi:Form{
    static string Source=Application.ExecutablePath;
    static string SourceDir=Path.GetDirectoryName(Source);
    static string Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FAM","Mesh-3.19.0");
    static string Link=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"Mesh.lnk");
    static Action<int> Progress;
    static bool staging,activating;
    static string Previous(){
        try{
            dynamic w=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            string old=w.CreateShortcut(Link).TargetPath;
            if(File.Exists(old)&&Path.GetFileName(old).Equals("Mesh.exe",StringComparison.OrdinalIgnoreCase)&&
                File.Exists(Path.Combine(Path.GetDirectoryName(old),"Mesh-Core.exe")))return old;
        }catch{}
        return null;
    }
    static void OtherLinks(string app,string old){
        if(old==null)return;
        foreach(string dir in new[]{Environment.GetFolderPath(Environment.SpecialFolder.Programs),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),@"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar")}){
            try{
                string path=Path.Combine(dir,"Mesh.lnk");
                if(!File.Exists(path))continue;
                dynamic w=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                dynamic link=w.CreateShortcut(path);
                if(!String.Equals((string)link.TargetPath,old,StringComparison.OrdinalIgnoreCase)||link.Arguments!="")continue;
                link.TargetPath=app;link.WorkingDirectory=Root;link.IconLocation=Target("Mesh.ico")+",0";link.Save();
            }catch{}
        }
    }
    static void WaitForPrevious(){
        var profile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FAM","Mesh");
        for(int n=0;n<450;n++){
            bool first;
            using(var lease=new Mutex(false,@"Local\FAM.Kiwi.39",out first)){
                if(first&&!File.Exists(Path.Combine(profile,"running"))){
                    try{
                        var path=Path.Combine(profile,"single.lock");
                        if(!File.Exists(path))return;
                        using(var f=new FileStream(path,FileMode.Open,FileAccess.ReadWrite,FileShare.None))return;
                    }catch(IOException){}
                }
            }
            Thread.Sleep(200);
        }
        throw new IOException("previous session");
    }
    static void Healthy(string app,string old){
        for(int i=0;i<2;i++){
            try{
                if(Run(app,"--background")==0&&Run(app,"--check")==0)return;
            }catch{}
            Thread.Sleep(750);
        }
        if(old!=null&&!String.Equals(app,old,StringComparison.OrdinalIgnoreCase)){
            Process.Start(new ProcessStartInfo{FileName=old,WorkingDirectory=Path.GetDirectoryName(old),UseShellExecute=false});
        }
        throw new IOException("restart");
    }
    static int Run(string app,string mode){
        using(var p=Process.Start(new ProcessStartInfo{FileName=app,WorkingDirectory=Path.GetDirectoryName(app),Arguments=mode,UseShellExecute=false,CreateNoWindow=true})){
            return p.WaitForExit(35000)?p.ExitCode:99;
        }
    }
    [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr hwnd,int attr,ref int v,int n);
    static string Hash(Stream s){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s));}
    static string Hash(string p){using(var f=File.OpenRead(p))return Hash(f);}
    static string Target(string name){
        string p=Path.GetFullPath(Path.Combine(Root,name));
        if(!p.StartsWith(Root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException();
        return p;
    }
    static void Copy(Stream s,string target,string digest){
        var parent=Path.GetDirectoryName(target);
        Directory.CreateDirectory(parent);
        GuardRoot();
        if((File.GetAttributes(parent)&FileAttributes.ReparsePoint)!=0)throw new IOException();
        if(File.Exists(target)){
            if((File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0||Hash(target)!=digest)throw new IOException("existing");
            return;
        }
        var tmp=target+"."+Guid.NewGuid().ToString("N")+".partial";
        using(var f=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None))s.CopyTo(f);
        if(Hash(tmp)!=digest)throw new IOException();
        File.Move(tmp,target);
    }
    static void Extract(){
        using(var package=Assembly.GetExecutingAssembly().GetManifestResourceStream("kiwi"))
        using(var archive=new ZipArchive(package,ZipArchiveMode.Read)){
            int index=0;
            foreach(var item in archive.Entries){
                var target=Target(item.FullName);
                string digest;using(var stream=item.Open())digest=Hash(stream);
                using(var stream=item.Open())Copy(stream,target,digest);
                index++;
                if(Progress!=null)Progress(5+80*index/archive.Entries.Count);
            }
        }
        var copy=Target("Mesh-Connect.exe");
        if(!String.Equals(Source,copy,StringComparison.OrdinalIgnoreCase)){
            using(var src=File.OpenRead(Source))Copy(src,copy,Hash(Source));
        }
    }
    static int Boot(bool dry){
        bool first;
        using(var mutex=new Mutex(true,@"Local\FAM.Kiwi.Setup392",out first)){
            if(!first)return 1;
            try{
                if(!dry&&File.Exists(Link)){
                    dynamic prev=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                    string exe=prev.CreateShortcut(Link).TargetPath;
                    if(String.Equals(Path.GetFileName(exe),"Mesh.exe",StringComparison.OrdinalIgnoreCase)){
                        var there=Path.GetDirectoryName(exe);
                        var dist=Path.Combine(there,"Mesh-Connect.exe");
                        if(ValidRoot(there)&&File.Exists(dist)&&Hash(dist)==Hash(Source))Root=there;
                    }
                }
                // A later extension bundle can share the same desktop version.
                // Keep an earlier verified install usable for rollback.
                if(!dry && File.Exists(Target("Mesh-Connect.exe")) && Hash(Target("Mesh-Connect.exe"))!=Hash(Source)){
                    Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FAM","Mesh-3.19.0-"+Hash(Source).Replace("-","").Substring(0,10));
                }
                if(!dry&&!ValidRoot(Root))throw new IOException();
                if(!dry)GuardRoot();
                Extract();
                if(staging)return 0;
                var ticket=Path.Combine(SourceDir,"Mesh.kiwi");
                if(!File.Exists(ticket))ticket=Path.Combine(SourceDir,"FAM.kiwi");
                bool guest=!dry&&!activating&&Path.GetFileName(Source).Equals("Mesh-Connect.exe",StringComparison.OrdinalIgnoreCase)&&File.Exists(ticket);
                if(guest){
                    var dest=Target("FAM.kiwi");
                    if(new FileInfo(ticket).Length>1700 || (File.GetAttributes(ticket)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                    if(!String.Equals(ticket,dest,StringComparison.OrdinalIgnoreCase)){
                        if(File.Exists(dest)){
                            if((File.GetAttributes(dest)&FileAttributes.ReparsePoint)!=0 || new FileInfo(dest).Length>1700)throw new IOException();
                            using(var input=File.OpenRead(dest)){
                                byte[] magic=new byte[7];
                                if(input.Read(magic,0,magic.Length)!=7||(System.Text.Encoding.ASCII.GetString(magic)!="Kiwi33\n"&&System.Text.Encoding.ASCII.GetString(magic)!="Mesh16\n"))throw new IOException();
                            }
                        }
                        var tmp=Target("handover-"+Guid.NewGuid().ToString("N"));
                        File.Copy(ticket,tmp);
                        if(File.Exists(dest))File.Replace(tmp,dest,null);else File.Move(tmp,dest);
                    }
                }
                if(dry)return 0;
                string app=Target("Mesh.exe"),old=Previous();
                if(activating){WaitForPrevious();Healthy(app,old);}
                OtherLinks(app,old);
                Register(app);
                if(Progress!=null)Progress(96);
                try{
                    dynamic sh=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                    dynamic link=sh.CreateShortcut(Link);
                    if((!File.Exists(Link)&&desktop)||String.Equals(Path.GetFileName((string)link.TargetPath),"Mesh.exe",StringComparison.OrdinalIgnoreCase)){
                        link.TargetPath=app;link.WorkingDirectory=Root;link.IconLocation=Target("Mesh.ico")+",0";link.Arguments="";link.Description="Mesh 3.19.0";link.Save();
                    }
                }catch{}
                // Follow the owner's existing Mesh startup choice across side-by-side upgrades.
                try{
                    var probe=new ProcessStartInfo{FileName=app,WorkingDirectory=Root,Arguments="--login-status",UseShellExecute=false,CreateNoWindow=true};
                    using(var p=Process.Start(probe)){
                        if(p.WaitForExit(5000)&&p.ExitCode==11){
                            probe.Arguments="--login-on";
                            using(var update=Process.Start(probe))update.WaitForExit(5000);
                        }
                    }
                }catch{}
                if(activating||guest||Path.GetFileName(Source)=="Mesh-Connect.exe")Process.Start(new ProcessStartInfo{FileName=app,WorkingDirectory=Root,Arguments=guest?"--connect":Path.GetFileName(Source)=="Mesh-Connect.exe"?"--devices":"",UseShellExecute=false});
                return 0;
            }finally{mutex.ReleaseMutex();}
        }
    }
    [STAThread]static int Main(string[] args){
        staging=args.Length==1&&args[0]=="--stage314";
        activating=args.Length==1&&args[0]=="--activate314";
        if(staging){try{return Boot(false);}catch{return 3;}}
        if(args.Length==1&&args[0]=="--check"){
            if(!ValidRoot(Root)||!ValidRoot(Root+"-A012345678")||ValidRoot(Root+"-other")||
               ValidRoot(Root+"-A0123456789")||ValidRoot(Path.Combine(Root,"Mesh-"+VersionLabel)))return 3;
            try{Root=Path.Combine(Path.GetTempPath(),"Mesh-check-"+Guid.NewGuid().ToString("N"));return Boot(true);}
            catch{return 3;}
            finally{try{if(Path.GetDirectoryName(Root)==Path.GetTempPath().TrimEnd(Path.DirectorySeparatorChar)&&Path.GetFileName(Root).StartsWith("Mesh-check-"))CleanTest();}catch{}}
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        if(args.Length==1&&args[0]=="--uninstall"){
            if(!InstalledHere())return 4;
            removing=true;Root=SourceDir;
        }
        if(args.Length==1&&args[0]=="--preview-setup"){
            using(var w=new Kiwi()) w.Preview();
            return 0;
        }
        Application.Run(new Kiwi());return Environment.ExitCode;
    }
}
