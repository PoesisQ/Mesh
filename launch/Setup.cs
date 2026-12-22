using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using Microsoft.Win32;

// Installer UI never starts a second backend on its own. Only a confirmed launch,
// a pairing hand-off or the application's staged upgrade can open the workbench.
partial class Kiwi {
    static bool desktop=true, removing;
    static Color Ink=Color.FromArgb(25,34,51), Muted=Color.FromArgb(78,90,110),
        Accent=Color.FromArgb(46,76,194), Paper=Color.FromArgb(248,249,252);
    static readonly string VersionLabel="3.16.2";
    bool busy, done, needsRuntime, preview;
    int percent;
    string detail="";
    readonly Image mark=Resource("brand"), qr=Resource("android");
    readonly SoftButton main=new SoftButton(true), extra=new SoftButton(false), cross=new SoftButton(false);
    readonly CheckBox shortcut=new CheckBox();
    static Image Resource(string key){
        using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(key))
        using(var image=Image.FromStream(s))return new Bitmap(image);
    }
    static GraphicsPath Capsule(int width,int height){
        var p=new GraphicsPath();p.AddArc(0,0,height,height,90,180);
        p.AddArc(width-height,0,height,height,-90,180);p.CloseFigure();return p;
    }
    static Font Ui(float size,bool strong){
        return new Font("Microsoft YaHei UI",size,strong?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel);
    }
    static void LabelAt(Graphics g,string text,int x,int y,int w,int h,float size,Color color,bool bold=false,bool center=false){
        using(var f=Ui(size,bold))
        using(var b=new SolidBrush(color))
        using(var fmt=new StringFormat{LineAlignment=StringAlignment.Center,Alignment=center?StringAlignment.Center:StringAlignment.Near})
            g.DrawString(text,f,b,new RectangleF(x,y,w,h),fmt);
    }
    class SoftButton:Button{
        readonly bool primary;
        bool hover;
        public bool X;
        public SoftButton(bool active){
            primary=active;Cursor=Cursors.Hand;FlatStyle=FlatStyle.Flat;FlatAppearance.BorderSize=0;
            SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer,true);
        }
        protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;Invalidate();}
        protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=false;Invalidate();}
        protected override void OnPaint(PaintEventArgs e){
            var g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;g.Clear(Paper);
            using(var path=Capsule(Width-1,Height-1))
            using(var b=new SolidBrush(primary?(hover?Color.FromArgb(32,61,170):Accent):(hover?Color.FromArgb(222,229,247):Color.FromArgb(234,238,247)))){
                g.FillPath(b,path);
                if(Focused&&ShowFocusCues)using(var p=new Pen(Ink,2))g.DrawPath(p,path);
            }
            if(X)using(var pen=new Pen(Ink,1.7f)){g.DrawLine(pen,12,12,24,24);g.DrawLine(pen,24,12,12,24);}
            else LabelAt(g,Text,0,0,Width,Height,15,primary?Color.White:Ink,true,true);
        }
    }
    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr w,IntPtr l);
    static bool AutoMode(){return activating||(!removing&&Path.GetFileName(Source).Equals("Mesh-Connect.exe",StringComparison.OrdinalIgnoreCase));}
    Kiwi(){
        FormBorderStyle=FormBorderStyle.None; BackColor=Paper; StartPosition=FormStartPosition.CenterScreen;
        AutoScaleMode=AutoScaleMode.None; ClientSize=new Size(648,352); Text="Mesh"; ForeColor=Ink;
        Icon=Icon.ExtractAssociatedIcon(Source); DoubleBuffered=true; KeyPreview=true;
        main.Bounds=new Rectangle(40,268,160,48);main.Text=removing?"卸载此版本":"安装 Mesh";
        extra.Bounds=new Rectangle(212,268,146,48);extra.Text="打开安装目录";extra.Visible=false;
        cross.Bounds=new Rectangle(590,20,36,36);cross.AccessibleName="关闭";cross.X=true;
        shortcut.Bounds=new Rectangle(44,207,282,30);shortcut.Text="  在桌面创建快捷方式";shortcut.Font=Ui(14,false);
        shortcut.Visible=!removing&&!File.Exists(Link);shortcut.Checked=true;shortcut.Cursor=Cursors.Hand;
        Controls.AddRange(new Control[]{main,extra,cross,shortcut});
        AcceptButton=main; CancelButton=cross;
        main.Click+=async(s,e)=>{
            if(needsRuntime){Process.Start("https://developer.microsoft.com/microsoft-edge/webview2/");return;}
            if(done){
                if(!removing)try{
                    Process.Start(new ProcessStartInfo{FileName=Target("Mesh.exe"),WorkingDirectory=Root,UseShellExecute=false});
                }catch{detail="打开失败。请在安装目录中运行 Mesh.exe。";Invalidate();return;}
                Close();return;
            }
            await BeginSetup();
        };
        extra.Click+=(s,e)=>{if(Directory.Exists(Root))Process.Start(new ProcessStartInfo(Root){UseShellExecute=true});};
        cross.Click+=(s,e)=>{if(!busy)Close();};
        FormClosing+=(s,e)=>{if(busy&&e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
        MouseDown+=(s,e)=>{if(e.Button==MouseButtons.Left&&e.Y<84){ReleaseCapture();SendMessage(Handle,161,(IntPtr)2,IntPtr.Zero);}};
        if(AutoMode()){Opacity=0;ShowInTaskbar=false;}
        Shown+=async delegate{
            try{int v=2;DwmSetWindowAttribute(Handle,33,ref v,4);}catch{}
            if(AutoMode()&&!preview)await BeginSetup();
        };
    }
    async Task BeginSetup(){
        if(busy)return;
        busy=true;main.Visible=cross.Visible=shortcut.Visible=false;desktop=shortcut.Checked;detail="";
        percent=3;Invalidate();
        Progress=value=>BeginInvoke(new Action(()=>{percent=value;Invalidate();}));
        try{
            var rc=await Task.Run(()=>removing?Uninstall():Boot(false));
            if(rc!=0)throw new IOException("concurrent");
            if(AutoMode()){busy=false;Close();return;}
            done=true;percent=100;
            if(!removing){
                extra.Visible=true;
                try{needsRuntime=(await Task.Run(()=>Run(Target("Mesh.exe"),"--check"))&4)!=0;}
                catch{needsRuntime=true;}
                if(needsRuntime)detail="请先安装 Microsoft Edge WebView2 运行时。";
            }
            main.Text=removing?"完成":needsRuntime?"下载 WebView2":"打开 Mesh";
            Environment.ExitCode=0;
        }catch(Exception e){
            Opacity=1;ShowInTaskbar=true;Environment.ExitCode=5;main.Text="重试";
            detail=e.Message=="running"?"请在设置里彻底退出 Mesh，再试一次。":
                e.Message=="existing"?"已有同名文件被修改。请先备份该版本目录。":
                e.Message=="concurrent"?"另一个安装程序正在运行。":
                e.Message=="previous session"?"旧版还在运行。等任务结束后再更新。":
                "请检查磁盘空间、目录权限及文件占用。";
        }finally{
            busy=false;Progress=null;
            if(!IsDisposed){main.Visible=cross.Visible=true;main.Focus();Invalidate();}
        }
    }
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);var g=e.Graphics;
        g.SmoothingMode=SmoothingMode.AntiAlias;g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
        g.DrawImage(mark,36,26,52,52);
        LabelAt(g,"Mesh",96,28,110,46,27,Ink,true);
        LabelAt(g,VersionLabel+"   /   Windows x64",186,32,230,40,13,Muted);
        string title=removing?(done?"已卸载此版本":busy?"正在卸载":"卸载 Mesh"):(done?"安装完成":busy?"正在安装":"安装到这台电脑");
        if(detail!=""&&!done)title=removing?"未完成卸载":"未完成安装";
        LabelAt(g,title,39,96,392,48,28,Ink,true);
        string line=detail!=""?detail:removing?"请先关闭「自动接入」里的运行通知并彻底退出。配对、对话和成果会保留。":
            done?"在「添加设备」里生成自己的配对码。":"仅为当前用户安装。首次启动会接入本机助手，\n可在「自动接入」中关闭运行通知。";
        LabelAt(g,line,41,144,392,56,15,Muted);
        if(!removing){
            g.FillRectangle(Brushes.White,448,88,144,144);
            g.InterpolationMode=InterpolationMode.NearestNeighbor;g.PixelOffsetMode=PixelOffsetMode.Half;
            g.DrawImage(qr,453,93,135,135);
            LabelAt(g,"扫码下载安卓版",397,238,246,30,16,Ink,true,true);
            LabelAt(g,"仅下载，不会自动连接",394,267,252,24,13,Muted,false,true);
        }
        if(!busy&&!done&&detail==""&&!removing&&File.Exists(Link))
            LabelAt(g,"保留原有配对和桌面入口",41,201,392,35,14,Muted);
        if(busy){
            using(var b=new SolidBrush(Color.FromArgb(225,230,242)))g.FillRectangle(b,44,273,312,6);
            using(var b=new SolidBrush(Accent))g.FillRectangle(b,44,273,312*percent/100,6);
            LabelAt(g,removing?"移除程序文件":"正在校验并写入程序文件",41,288,360,26,14,Muted);
        }
    }
    internal void Preview(){
        using(var img=new Bitmap(Width,Height)){
            preview=true;Opacity=0;ShowInTaskbar=false;Show();DrawToBitmap(img,new Rectangle(Point.Empty,Size));img.Save("mesh-setup-preview.png",System.Drawing.Imaging.ImageFormat.Png);
        }
    }
    protected override void Dispose(bool disposing){
        if(disposing){mark.Dispose();qr.Dispose();}
        base.Dispose(disposing);
    }
}
