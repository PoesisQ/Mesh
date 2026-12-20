// Small Windows companion to the local FAM application. No extension management.
using System;
using System.IO;
using System.Net;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;
class FamStart : Form {
    static readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string extension = Path.Combine(root, "web-control");
    static readonly string exe = Path.Combine(root, "Mesh-Core.exe");
    static string marker = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "FAM", "Mesh", "running");
    static bool LocalFiles() {
        foreach (var file in new [] { "manifest.json","connect.html","site.js","runner.js","connect.js" })
            if (!File.Exists(Path.Combine(extension,file))) return false;
        return File.Exists(exe);
    }
    static string Running() {
        try {
            if (!File.Exists(marker) || new FileInfo(marker).Length>180) return null;
            string address=File.ReadAllText(marker);
            if (!Regex.IsMatch(address,@"\Ahttp://127\.0\.0\.1:[0-9]{3,5}/#desk-[a-f0-9]{64}\z")) return null;
            var req=(HttpWebRequest)WebRequest.Create(address.Substring(0,address.IndexOf('#')));
            req.AllowAutoRedirect=false;req.Proxy=null;req.Timeout=1500;req.ReadWriteTimeout=1500;
            using (var res=(HttpWebResponse)req.GetResponse()) {
                if (res.StatusCode!=HttpStatusCode.OK || res.ContentLength>32768 || res.ContentLength<1) return null;
                using (var reader=new StreamReader(res.GetResponseStream())) {
                    string s=reader.ReadToEnd();
                    if ((!s.Contains("Mesh") && !s.Contains("FAM")) || !s.Contains("/flow.js")) return null;
                }
            }
            return File.ReadAllText(marker)==address ? address : null;
        } catch {return null;}
    }
    static string GetDesk() {
        string url=Running(); if(url!=null)return url;
        if(testing||!LocalFiles())return null;
        using(var process=Process.Start(new ProcessStartInfo{FileName=exe,Arguments="--no-open",WorkingDirectory=root,
            UseShellExecute=false,CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden})) {
            for(int i=0;i<96;i++){
                Thread.Sleep(250); url=Running(); if(url!=null)return url;
                if(process.HasExited && i>12)break;
            }
        }
        return null;
    }
    static int Login(string command) {
        string item=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup),"Mesh.lnk");
        string program=Application.ExecutablePath;
        dynamic wsh=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link=wsh.CreateShortcut(item);
        if(File.Exists(item)){
            if((link.Description!="Mesh · 登录后运行" && link.Description!="FAM 3.9 · 登录后运行" && link.Description!="FAM 3.8 · 登录后运行" && link.Description!="FAM 3.5 · 登录后运行" && link.Description!="FAM 3.4.1 · 登录后运行" && link.Description!="FAM 3.6 · 登录后运行" && link.Description!="FAM 3.7 · 登录后运行" && link.Description!="FAM 3.4 · 登录后运行" && link.Description!="FAM 3.3 · 登录后运行") || link.Arguments!="--background")return 12;
            if(!String.Equals((string)link.TargetPath,program,StringComparison.OrdinalIgnoreCase) && command!="--login-on")return 11;
        }
        if(command=="--login-off"&&File.Exists(item))File.Delete(item);
        if(command=="--login-on"){
            link.TargetPath=program;link.Arguments="--background";
            link.WorkingDirectory=root;link.Description="Mesh · 登录后运行";link.Save();
        }
        return File.Exists(item)?10:0;
    }

    static readonly string profile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"FAM","KiwiWindow");
    static bool connect,devices;
    static bool testing=false;
    static string results=null;
    static readonly int reveal=RegisterWindowMessage("FAM.Kiwi.Window39.Show");
    [DllImport("user32.dll")] static extern int RegisterWindowMessage(string name);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr wnd,int msg,IntPtr w,IntPtr l);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr value);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd,int attribute,ref int value,int size);
    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr hwnd, int msg, IntPtr w, IntPtr l);
    WebView2 web;
    string origin,fail;
    bool loaded,ready;
    Rectangle closeRect, retryRect;
    static Color light=Color.FromArgb(248,249,252),dark=Color.FromArgb(20,21,26);
    [DllImport("user32.dll")] static extern int SetWindowRgn(IntPtr hwnd,IntPtr region,bool redraw);
    [DllImport("gdi32.dll")] static extern IntPtr CreateRectRgn(int l,int t,int r,int b);
    [DllImport("gdi32.dll")] static extern IntPtr CreatePolygonRgn(Point[] pts,int count,int winding);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("user32.dll")] static extern bool SystemParametersInfo(int op,int param,out int value,int flags);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr wnd,IntPtr after,int x,int y,int cx,int cy,int flags);
    [StructLayout(LayoutKind.Sequential)] struct Sizing39 {public Point reserve,maxSize,maxPosition,minTrack,maxTrack;}
    Rectangle beforeFull;
    bool fullscreen,wasMax,started,opening=true,changing;
    readonly string presentation=Path.Combine(profile,"presentation");
    readonly System.Windows.Forms.Timer pulse=new System.Windows.Forms.Timer{Interval=15};
    readonly Stopwatch elapsed=new Stopwatch();
    int frames39;
    void Corner39(int v){
        try{DwmSetWindowAttribute(Handle,33,ref v,4);}catch{}
    }
    void Cut39(IntPtr region){
        if(region!=IntPtr.Zero&&SetWindowRgn(Handle,region,true)==0)DeleteObject(region);
    }
    void Complete39(){
        pulse.Stop();opening=false;
        if(!IsHandleCreated)return;
        SetWindowRgn(Handle,IntPtr.Zero,true);
        Corner39(fullscreen||WindowState==FormWindowState.Maximized?1:2);
        try{int n=0;DwmSetWindowAttribute(Handle,3,ref n,4);}catch{}
        Invalidate();
    }
    void Tick39(object sender,EventArgs e){
        double t=Math.Min(1,elapsed.Elapsed.TotalMilliseconds/425.0);
        if(t>=1||IsDisposed||WindowState==FormWindowState.Minimized){Complete39();return;}
        // A smooth circle stretches into a three-lobed membrane, then clears every corner.
        double progress=t*t*(3-2*t);
        int x=ClientSize.Width/2,y=ClientSize.Height/2;
        double radius=Math.Sqrt((double)x*x+(double)y*y)*1.06*progress;
        double wave=Math.Sin(Math.PI*progress);
        var pts=new Point[160];
        for(int i=0;i<pts.Length;i++){
            double a=i*2*Math.PI/pts.Length;
            double r=radius*(1+wave*(.117*Math.Sin(3*a+4*t)+.048*Math.Sin(5*a-4*t)+.018*Math.Cos(7*a+2*t)));
            pts[i]=new Point(x+(int)Math.Round(r*Math.Cos(a)),y+(int)Math.Round(r*Math.Sin(a)));
        }
        Cut39(CreatePolygonRgn(pts,pts.Length,2));frames39++;
    }
    void Reveal39(){
        if(started||IsDisposed)return;
        started=true;
        int enabled;
        if(SystemParametersInfo(0x1042,0,out enabled,0)&&enabled==0){Complete39();return;}
        pulse.Tick+=Tick39;elapsed.Restart();pulse.Start();
    }
    async void First39(){
        if(!testing){
            try{
                string mode=File.ReadAllText(presentation);
                if(mode=="max")WindowState=FormWindowState.Maximized;
                else if(mode=="full")Full39();
            }catch{}
        }
        var pending=LoadApp();
        await Task.Delay(1050);
        if(!IsDisposed&&!started)Reveal39();
        await pending;
    }
    void Full39(){
        changing=true;
        try{
            if(!fullscreen){
                var screen=Screen.FromHandle(Handle);
                wasMax=WindowState==FormWindowState.Maximized;
                beforeFull=wasMax?RestoreBounds:Bounds;
                fullscreen=true;
                if(wasMax)WindowState=FormWindowState.Normal;
                Corner39(1);
                var r=screen.Bounds;
                SetWindowPos(Handle,testing?IntPtr.Zero:(IntPtr)(-1),r.Left,r.Top,r.Width,r.Height,testing?0x14:0x10);
            }else{
                fullscreen=false;
                SetWindowPos(Handle,(IntPtr)(-2),beforeFull.X,beforeFull.Y,beforeFull.Width,beforeFull.Height,0x10);
                if(wasMax){MaximizedBounds=Screen.FromControl(this).WorkingArea;WindowState=FormWindowState.Maximized;}
                Corner39(wasMax?1:2);
            }
        }finally{changing=false;State();}
    }
    void Save39(){
        pulse.Stop();pulse.Dispose();
        if(testing||!ready||WindowState==FormWindowState.Minimized)return;
        try{File.WriteAllText(presentation,fullscreen?"full":WindowState==FormWindowState.Maximized?"max":"window");}catch{}
    }
    FamStart(){
        Text="Mesh";
        Icon=System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        DoubleBuffered=true;FormBorderStyle=FormBorderStyle.None;
        StartPosition=FormStartPosition.Manual;
        var work=Screen.FromPoint(Cursor.Position).WorkingArea;
        MinimumSize=new Size(Math.Min(760,work.Width),Math.Min(565,work.Height));
        float dpi;using(var g=Graphics.FromHwnd(IntPtr.Zero)){dpi=g.DpiX/96f;}
        Size=new Size(Math.Min((int)(1170*dpi),(int)(work.Width*.9)),Math.Min((int)(850*dpi),(int)(work.Height*.91)));
        Location=testing ? new Point(-16000,-16000) : new Point(work.X+(work.Width-Width)/2,work.Y+(work.Height-Height)/2);
        ShowInTaskbar=!testing;MaximizedBounds=work;
        BackColor=light;
        try{if(File.ReadAllText(Path.Combine(profile,"tone"))=="dark")BackColor=dark;}catch{}
        Padding=Padding.Empty;
        Shown+=delegate{First39();};
        FormClosed+=delegate{Save39();};
        Activated+=delegate{if(fullscreen&&!testing)TopMost=true;};
        Deactivate+=delegate{if(fullscreen&&!testing)TopMost=false;};
        SizeChanged+=delegate{
            if(WindowState==FormWindowState.Normal)MaximizedBounds=Screen.FromControl(this).WorkingArea;
            if(!opening&&!changing)Corner39(fullscreen||WindowState==FormWindowState.Maximized?1:2);
            State();Invalidate();
        };
        LocationChanged+=delegate{if(!testing && WindowState==FormWindowState.Normal)MaximizedBounds=Screen.FromControl(this).WorkingArea;};
    }
    protected override CreateParams CreateParams {
        get{var p=base.CreateParams;p.Style|=0x20000|0x10000|0x80000;return p;}
    }
    protected override void OnHandleCreated(EventArgs e){
        base.OnHandleCreated(e);
        if(opening){
            try{int n=1;DwmSetWindowAttribute(Handle,3,ref n,4);}catch{}
            Corner39(1);Cut39(CreateRectRgn(0,0,0,0));
        }
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==reveal && !testing){
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            Show();Activate();
            if(m.WParam.ToInt32()!=0){devices=m.WParam.ToInt32()==2;connect=true;OpenConnection();}
            if(!loaded && fail!=null)Retry();
            return;
        }
        if(m.Msg==0x83){m.Result=IntPtr.Zero;return;}
        if(m.Msg==0x24 && m.LParam!=IntPtr.Zero && IsHandleCreated){
            base.WndProc(ref m);
            var mm=(Sizing39)Marshal.PtrToStructure(m.LParam,typeof(Sizing39));
            var scr=Screen.FromHandle(Handle);var r=fullscreen?scr.Bounds:scr.WorkingArea;
            mm.maxPosition=new Point(r.Left-scr.Bounds.Left,r.Top-scr.Bounds.Top);
            mm.maxSize=new Point(r.Width,r.Height);
            mm.maxTrack=new Point(Math.Max(mm.maxTrack.X,scr.Bounds.Width),Math.Max(mm.maxTrack.Y,scr.Bounds.Height));
            Marshal.StructureToPtr(mm,m.LParam,false);return;
        }
        if(m.Msg==0x112 && (m.WParam.ToInt64()&0xfff0)==0xf030 && fullscreen){Full39();return;}
        if(m.Msg==0x84 && !fullscreen && WindowState==FormWindowState.Normal){
            int pos=unchecked((int)m.LParam.ToInt64());
            var pt=PointToClient(new Point((short)(pos&65535),(short)(pos>>16)));
            int x=pt.X<5?-1:pt.X>=Width-5?1:0,y=pt.Y<5?-1:pt.Y>=Height-5?1:0;
            if(x!=0||y!=0){m.Result=(IntPtr)(y<0?(x<0?13:x>0?14:12):y>0?(x<0?16:x>0?17:15):x<0?10:11);return;}
        }
        base.WndProc(ref m);
    }
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);if(loaded)return;
        var g=e.Graphics;var col=BackColor==dark?Color.WhiteSmoke:Color.FromArgb(28,35,49);
        g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
        closeRect=new Rectangle(Width-54,6,44,42);
        using(var pen=new Pen(col,2)){
            g.DrawLine(pen,Width-39,20,Width-25,34);g.DrawLine(pen,Width-25,20,Width-39,34);
        }
        var mid=new StringFormat{Alignment=StringAlignment.Center,LineAlignment=StringAlignment.Center};
        g.DrawIcon(Icon,new Rectangle(Width/2-36,Height/2-106,72,72));
        using(var f=new Font("Microsoft YaHei UI",12))
        using(var b=new SolidBrush(col)){
            g.DrawString(fail??"正在打开工作台",f,b,new Rectangle(25,Height/2-22,Width-50,64),mid);
            if(fail!=null){
                retryRect=new Rectangle(Width/2-64,Height/2+56,128,44);
                using(var accent=new SolidBrush(Color.FromArgb(50,79,193))){
                    g.FillEllipse(accent,retryRect.X,retryRect.Y,44,44);g.FillEllipse(accent,retryRect.Right-44,retryRect.Y,44,44);
                    g.FillRectangle(accent,retryRect.X+22,retryRect.Y,84,44);
                    g.DrawString("重新打开",f,Brushes.White,retryRect,mid);
                }
            }
        }
    }
    protected override void OnMouseDown(MouseEventArgs e){
        base.OnMouseDown(e);
        if(e.Button!=MouseButtons.Left||loaded)return;
        if(closeRect.Contains(e.Location)){Close();return;}
        if(fail!=null&&retryRect.Contains(e.Location)){Retry();return;}
        if(e.Y<48){ReleaseCapture();SendMessage(Handle,0xA1,(IntPtr)2,IntPtr.Zero);}
    }
    async void Retry(){if(fail!=null){fail=null;Invalidate();await LoadApp();}}
    void Fault(string text){
        if(IsDisposed)return;
        loaded=ready=false;fail=text;Reveal39();
        if(web!=null)web.Visible=false;
        Invalidate();
        if(testing){File.WriteAllText(Path.Combine(results,"error"),text);Environment.ExitCode=4;Close();}
    }
    void State(){
        if(!ready||web==null||web.IsDisposed)return;
        try{
          web.CoreWebView2.PostWebMessageAsString(fullscreen||WindowState==FormWindowState.Maximized?"restore":"max");
          web.CoreWebView2.PostWebMessageAsString(fullscreen?"full39":WindowState==FormWindowState.Maximized?"max39":"normal39");
        }catch{}
    }
    void OpenConnection(){
        if(!connect||!ready)return;
        connect=false;web.CoreWebView2.PostWebMessageAsString(devices?"devices":"connect");
    }
    bool Local(string value){
        Uri u;return Uri.TryCreate(value,UriKind.Absolute,out u) && u.GetLeftPart(UriPartial.Authority)==origin && u.AbsolutePath=="/" && u.UserInfo=="" && u.Query=="";
    }
    static void External(string value){
        Uri u;
        if(!Uri.TryCreate(value,UriKind.Absolute,out u)||u.Scheme!="https"||u.UserInfo!="")return;
        try{Process.Start(new ProcessStartInfo(u.AbsoluteUri){UseShellExecute=true});}catch{}
    }
    void Files(string text){
        var handles=new System.Collections.Generic.List<object>();
        try{
            var names=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<string[]>(text);
            foreach(string name in names){
                if(!Regex.IsMatch(name,@"^[a-zA-Z]:\\")||!File.Exists(name)||(File.GetAttributes(name)&(FileAttributes.Directory|FileAttributes.ReparsePoint))!=0)throw new IOException();
                handles.Add(web.CoreWebView2.Environment.CreateWebFileSystemFileHandle(name,CoreWebView2FileSystemHandlePermission.ReadOnly));
            }
            web.CoreWebView2.PostWebMessageAsJson("\"files38\"",handles);
        }catch{web.CoreWebView2.PostWebMessageAsString("files38");}
    }
    void Download(object sender,CoreWebView2DownloadStartingEventArgs a){
        if(!Local(web.CoreWebView2.Source)){a.Cancel=true;return;}
        a.Handled=true;
        var d=a.DownloadOperation;
        try{
            string proposed=Path.GetFullPath(a.ResultFilePath),dest=Path.GetDirectoryName(proposed),baseName=Path.GetFileNameWithoutExtension(proposed),ext=Path.GetExtension(proposed);
            if(!Directory.Exists(dest)||string.IsNullOrWhiteSpace(baseName))throw new IOException();
            for(int i=1;File.Exists(proposed);i++)proposed=Path.Combine(dest,baseName+" ("+i+")"+ext);
            a.ResultFilePath=proposed;
            d.StateChanged+=(s,e)=>{
                if(IsDisposed || web.IsDisposed||d.State==CoreWebView2DownloadState.InProgress)return;
                try{web.CoreWebView2.PostWebMessageAsString(d.State==CoreWebView2DownloadState.Completed?"saved38":"failed38");}catch{}
            };
        }catch{a.Cancel=true;web.CoreWebView2.PostWebMessageAsString("failed38");}
    }
    void Message(object sender,CoreWebView2WebMessageReceivedEventArgs a){
        if(!Local(a.Source))return;
        string op;try{op=a.TryGetWebMessageAsString();}catch{return;}
        if(op!=null&&op.StartsWith("files38:",StringComparison.Ordinal)){Files(op.Substring(8));return;}
        if(op!=null&&op.StartsWith("size:")&&!fullscreen&&WindowState==FormWindowState.Normal){
            int edge;if(int.TryParse(op.Substring(5),out edge)&&edge>=10&&edge<=17){
                Point p=Cursor.Position;ReleaseCapture();SendMessage(Handle,0xa1,(IntPtr)edge,(IntPtr)((p.Y<<16)|(p.X&65535)));
            }return;
        }
        switch(op){
            case "ready":
                ready=true;State();OpenConnection();if(loaded)Reveal39();
                if(testing)Snapshot();
                break;
            case "close":BeginInvoke(new Action(Close));break;
            case "min":WindowState=FormWindowState.Minimized;break;
            case "full":Full39();break;
            case "max":if(fullscreen){Full39();break;}WindowState=WindowState==FormWindowState.Maximized?FormWindowState.Normal:FormWindowState.Maximized;break;
            case "dark":case "light":
                BackColor=op=="dark"?dark:light;
                if(!testing)try{File.WriteAllText(Path.Combine(profile,"tone"),op);}catch{}
                break;
        }
    }
    async Task LoadApp(){
        try{
            var urlTask=Task.Run(new Func<string>(GetDesk));
            string data=testing?Path.Combine(results,"window"):profile;
            Directory.CreateDirectory(data);
            var env=await CoreWebView2Environment.CreateAsync(null,data);
            if(IsDisposed)return;
            if(web!=null){Controls.Remove(web);web.Dispose();}
            web=new WebView2{Dock=DockStyle.Fill,Visible=false,DefaultBackgroundColor=BackColor};
            Controls.Add(web);
            await web.EnsureCoreWebView2Async(env);
            var w=web.CoreWebView2;
            w.Settings.AreBrowserAcceleratorKeysEnabled=false;
            w.Settings.AreDefaultContextMenusEnabled=false;w.Settings.IsStatusBarEnabled=false;
            w.Settings.IsNonClientRegionSupportEnabled=true;
            w.Settings.IsWebMessageEnabled=true;
            w.Settings.AreDefaultScriptDialogsEnabled=false;
            w.Settings.IsBuiltInErrorPageEnabled=false;
            w.WebMessageReceived+=Message;w.DownloadStarting+=Download;
            string url=await urlTask;
            if(url==null){Fault("无法连接本机工作台。请先退出正在运行的旧版 Mesh。");return;}
            origin=new Uri(url).GetLeftPart(UriPartial.Authority);
            w.NavigationStarting+=(o,a)=>{if(!Local(a.Uri)){a.Cancel=true;if(a.IsUserInitiated)External(a.Uri);}};
            w.NewWindowRequested+=(o,a)=>{a.Handled=true;if(a.IsUserInitiated)External(a.Uri);};
            w.NavigationCompleted+=(o,a)=>{
                if(!a.IsSuccess){if(!loaded)Fault("工作台暂时无法打开。");return;}
                loaded=true;fail=null;web.Visible=true;web.Focus();if(ready)Reveal39();
            };
            w.ProcessFailed+=(o,a)=>{if(a.ProcessFailedKind==CoreWebView2ProcessFailedKind.BrowserProcessExited||a.ProcessFailedKind==CoreWebView2ProcessFailedKind.RenderProcessExited)Fault("窗口已断开，后台任务仍可继续。");};
            w.Navigate(url);
        }catch(Exception e){
            if(testing)File.WriteAllText(Path.Combine(results,"diagnostic.txt"),e.GetType().Name+" "+e.HResult);
            Fault(e is WebView2RuntimeNotFoundException?"请先安装 Microsoft Edge WebView2 运行时。":"无法打开应用窗口。请检查应用文件是否齐全。");
        }
    }

    async void Snapshot(){
#if QA
        try{
            var w=web.CoreWebView2;
            await Task.Delay(830);
            string ok=await w.ExecuteScriptAsync("document.documentElement.classList.contains('native38')&&getComputedStyle(document.getElementById('drag38')).webkitAppRegion==='drag'&&!!document.querySelector('.content36')");
            if(ok!="true")throw new Exception("frame");
            using(var f=File.Create(Path.Combine(results,"native38.png")))await w.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
            if(opening||web.Bounds!=ClientRectangle||PointToScreen(Point.Empty)!=Bounds.Location)throw new Exception("top margin");
            var saved=Bounds;
            var display=Screen.FromHandle(Handle);
            Cut39(CreateRectRgn(0,0,0,0));
            await w.ExecuteScriptAsync("document.querySelector('[data-win=full]').click()");
            await Task.Delay(250);
            if(!fullscreen||Bounds!=display.Bounds||web.Bounds!=ClientRectangle||PointToScreen(Point.Empty)!=Bounds.Location)throw new Exception("display bounds "+Bounds+" "+display.Bounds);
            if(await w.ExecuteScriptAsync("document.documentElement.classList.contains('full39')")!="true")throw new Exception("full state");
            await w.ExecuteScriptAsync("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))");
            await Task.Delay(220);
            if(fullscreen||Bounds!=saved)throw new Exception("restore "+Bounds+" "+saved);
            await w.ExecuteScriptAsync("document.querySelector('[data-win=max]').click()");
            await Task.Delay(230);
            if(WindowState!=FormWindowState.Maximized||Bounds!=display.WorkingArea||web.Bounds!=ClientRectangle||PointToScreen(Point.Empty)!=Bounds.Location)throw new Exception("max bounds "+Bounds+" "+display.WorkingArea);
            await w.ExecuteScriptAsync("document.querySelector('[data-win=max]').click()");
            await Task.Delay(250);
            if(WindowState!=FormWindowState.Normal||Bounds!=saved)throw new Exception("restore max");
            File.WriteAllText(Path.Combine(results,"display39.txt"),"window="+saved.Size+" max="+display.WorkingArea+" full="+display.Bounds+" client offset=0,0 frames="+frames39);
            SetWindowRgn(Handle,IntPtr.Zero,true);
            string dir=new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(Path.Combine(results,"fixtures"));
            await w.ExecuteScriptAsync("recent38="+dir+";const probe38=document.createElement('input');probe38.type='file';probe38.multiple=true;probe38.hidden=true;document.body.append(probe38);probe38.click()");
            await Task.Delay(520);
            if(await w.ExecuteScriptAsync("document.querySelectorAll('.paths38 label').length")!="2")throw new Exception("picker");
            await w.ExecuteScriptAsync("for(let b of document.querySelectorAll('.paths38 label'))b.click();document.querySelector('.action38 .primary').click()");
            await Task.Delay(630);
            if(await w.ExecuteScriptAsync("probe38.files.length")!="2")throw new Exception("handles");
            if(await w.ExecuteScriptAsync("probe38.files[0].size+probe38.files[1].size")!="13")throw new Exception("bytes");
            await w.ExecuteScriptAsync("theme38('dark')");
            await Task.Delay(640);
            await w.ExecuteScriptAsync("document.getElementById('settings').click()");
            await Task.Delay(420);
            if(await w.ExecuteScriptAsync("document.querySelector('#layer').open&&document.documentElement.dataset.tone==='dark'")!="true")throw new Exception("sheet");
            using(var f=File.Create(Path.Combine(results,"nativeDark38.png")))await w.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
            await w.ExecuteScriptAsync("document.getElementById('close').click();document.querySelector('[data-win=close]').click()");
        }catch(Exception e){Fault("check "+e.GetType().Name+" "+e.Message);}
#else
        await Task.Yield();
#endif
    }
    [STAThread] static void Main(string[] args){
        if(args.Length==1 && args[0]=="--background"){Environment.ExitCode=GetDesk()==null?1:0;return;}
        if(args.Length==1 && args[0].StartsWith("--login-")){
            try{Environment.ExitCode=Login(args[0]);}catch{Environment.ExitCode=12;}return;
        }
        if(args.Length>0&&args[0]=="--check"){
            int bits=0;if(!LocalFiles())bits|=1;if(Running()==null)bits|=2;
            try{if(String.IsNullOrEmpty(CoreWebView2Environment.GetAvailableBrowserVersionString()))bits|=4;}catch{bits|=4;}
            Environment.ExitCode=bits;return;
        }
#if QA
        if(args.Length!=1||!File.Exists(Path.Combine(args[0],"running"))){Environment.ExitCode=15;return;}
        results=Path.GetFullPath(args[0]);marker=Path.Combine(results,"running");testing=true;
#endif
        devices=args.Length==1&&args[0]=="--devices";connect=devices||args.Length==1&&args[0]=="--connect";
        bool first;
        using(var mutex=new Mutex(true,testing?"Local\\FAM.Kiwi.QA."+Process.GetCurrentProcess().Id:"Local\\FAM.Kiwi.39",out first)){
            if(!first){PostMessage((IntPtr)0xffff,reveal,(IntPtr)(devices?2:connect?1:0),IntPtr.Zero);return;}
            try{SetProcessDpiAwarenessContext((IntPtr)(-4));}catch{}
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new FamStart());
            mutex.ReleaseMutex();
        }
    }
}
