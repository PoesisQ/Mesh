// Windows accessibility adapter for FAM. Only matches an original native app,
// an exact conversation URL, a single running control and its current identity.
// No keystrokes, focus changes, coordinates or transport/session credentials.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Automation;
using System.Security.Cryptography;
using System.Text;
using System.Runtime.InteropServices;

class NativeWindow {
    const TreeScope Desc=TreeScope.Descendants;
    static Condition TypeIs(ControlType t){return new PropertyCondition(AutomationElement.ControlTypeProperty,t);}
    static Condition Named(string name){return new PropertyCondition(AutomationElement.NameProperty,name);}
    static string[] stopA={"Cancel (Ctrl+D)","Cancel (Ctrl + D)","Cancel (⌃D)","取消 (Ctrl+D)","取消 (Ctrl + D)"};
    static string[] stopC={"Stop generating","Stop response","Stop turn","Stop (Esc)","停止生成","停止回复","停止 (Esc)"};
    static string[] ackA={"User cancelled agent execution.","User cancelled agent execution","用户已取消智能体执行。","用户已取消代理执行。"};
    static string[] ackC={"Turn interrupted","Turn was interrupted","已中断","回合已中断"};
    static Condition Names(string[] names){return new OrCondition(names.Select(s=>Named(s)).ToArray());}
    static string Value(AutomationElement doc) {
        object pat;
        return doc.TryGetCurrentPattern(ValuePattern.Pattern,out pat) ? ((ValuePattern)pat).Current.Value : "";
    }
    public string tid,kind,token;
    public AutomationElement doc,button;
    static string Identity(AutomationElement el){return String.Join(".",el.GetRuntimeId());}
    string ID(){
        Uri uri;
        if(!Uri.TryCreate(Value(doc),UriKind.Absolute,out uri))return "";
        if(kind=="agy" && !(uri.IsLoopback && uri.Scheme=="https"))return "";
        if(kind=="codex" && !(uri.Scheme=="app"||uri.Scheme=="codex"||uri.IsLoopback))return "";
        var m=Regex.Match(uri.AbsolutePath,kind=="agy"?@"^/c/([0-9a-fA-F-]{36})/?$":@"^/(?:threads?|c|local)/([0-9a-fA-F-]{36})/?$");
        return m.Success ? m.Groups[1].Value : "";
    }
    AutomationElement StopButton(){
        var hits=doc.FindAll(Desc,new AndCondition(TypeIs(ControlType.Button),Names(kind=="agy"?stopA:stopC)));
        if(hits.Count!=1 || !hits[0].Current.IsEnabled || hits[0].Current.IsOffscreen)return null;
        return hits[0];
    }
    HashSet<string> Receipts(){
        var nodes=doc.FindAll(Desc,new AndCondition(TypeIs(ControlType.Text),Names(kind=="agy"?ackA:ackC)));
        return new HashSet<string>(nodes.Cast<AutomationElement>().Select(e=>Identity(e)+"|"+e.Current.Name));
    }
    static List<NativeWindow> Match(string filter) {
        var all=new List<NativeWindow>();
        foreach(var kind in new[]{"agy","codex"}){
            var app=kind=="agy"?"Antigravity":"Codex";
            var pids=new HashSet<int>(Process.GetProcessesByName(app).Select(p=>p.Id));
            if(kind=="codex")foreach(var proc in Process.GetProcessesByName("ChatGPT"))pids.Add(proc.Id);
            if(pids.Count==0)continue;
            foreach(AutomationElement window in AutomationElement.RootElement.FindAll(TreeScope.Children,Condition.TrueCondition)){
                try {
                    if(!pids.Contains(window.Current.ProcessId))continue;
                    foreach(AutomationElement doc in window.FindAll(Desc,TypeIs(ControlType.Document))){
                        var x=new NativeWindow{doc=doc,kind=kind};
                        string id=x.ID();
                        if(id=="" || filter!="" && id!=filter)continue;
                        x.tid=id;x.button=x.StopButton();
                        if(x.button!=null){
                            using(var h=SHA256.Create()){
                                string b=kind+"|"+id+"|"+window.Current.ProcessId+"|"+Identity(doc)+"|"+Identity(x.button);
                                x.token=BitConverter.ToString(h.ComputeHash(Encoding.UTF8.GetBytes(b))).Replace("-","").Substring(0,24);
                            }
                        }
                        all.Add(x);
                    }
                }catch(ElementNotAvailableException){}
            }
        }
        return all;
    }
    [MTAThread] static int Main(string[] a){
        try{
            if(a.Length==1 && a[0]=="list"){
                var windows=Match("");
                foreach(var x in windows)
                    if(windows.Count(w=>w.tid==x.tid)==1)Console.WriteLine(x.kind+" "+x.tid+" "+(x.token??"idle"));
                return 0;
            }
            if(a.Length!=3||a[0]!="interrupt"||a[1].Length!=36)return 1;
            var hits=Match(a[1]);
            if(hits.Count!=1)return 2;
            var target=hits[0];
            if(target.token!=a[2]||target.button==null)return 3;
            var seen=target.Receipts();
            var button=target.StopButton();object invoke;
            if(button==null|| Identity(button)!=Identity(target.button)||!button.TryGetCurrentPattern(InvokePattern.Pattern,out invoke)||target.ID()!=target.tid)return 4;
            var sw=Stopwatch.StartNew();
            ((InvokePattern)invoke).Invoke();
            Console.WriteLine("requested");Console.Out.Flush();
            while(sw.ElapsedMilliseconds<5000) {
                Thread.Sleep(75);
                if(target.ID()!=target.tid)return 5;
                if(target.StopButton()!=null)continue;
                if(target.Receipts().Except(seen).Any()){
                    long ms=sw.ElapsedMilliseconds;
                    Thread.Sleep(350);
                    if(target.ID()!=target.tid||target.StopButton()!=null)return 6;
                    Console.WriteLine("confirmed "+ms);return 0;
                }
            }
            return 7;
        }catch(Exception e){Console.Error.WriteLine(e.GetType().Name);return 8;}
    }
}
