// Minimal .NET callback. stdin stays local. No prompt or tool contents leave the hook.
using System;
using System.IO;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map=System.Collections.Generic.Dictionary<string,object>;
class FamHook {
    static object Field(Map d,string k){object v;return d.TryGetValue(k,out v)?v:null;}
    static string Dispatch(string[] args){
        if(args.Length!=2)return "{}";
        var file=Path.Combine(args[0],"running");
        if(!File.Exists(file))return "{}";
        var match=Regex.Match(File.ReadAllText(file),@"\A(http://127\.0\.0\.1:[0-9]{3,5})/#desk-([a-f0-9]{64})\z");
        if(!match.Success)return "{}";
        var js=new JavaScriptSerializer{MaxJsonLength=Int32.MaxValue};
        var d=js.Deserialize<Map>(Console.In.ReadToEnd());
        bool ag=args[1]=="agy";
        var tid=Field(d,ag?"conversationId":"session_id");
        if(ag&&d.ContainsKey("rootConversationId")&&!Object.Equals(tid,d["rootConversationId"]))return "{}";
        if(!ag&&(!String.IsNullOrEmpty(Field(d,"agent_id")as string)||!String.IsNullOrEmpty(Field(d,"agent_type")as string)))return "{}";
        var path=(Field(d,"transcriptPath")as string??"").Replace('\\','/');
        var body=new {op="step35",provider=args[1],tid=tid,cwd=Field(d,"cwd"),topic=Field(d,ag?"hookEventName":"hook_event_name"),origin=ag?(path.Contains("/antigravity/")?"desktop":"cli"):"codex",step=Field(d,"invocationNum"),turn=Field(d,"turn_id")};
        var url=match.Groups[1].Value;
        var req=(HttpWebRequest)WebRequest.Create(url+"/api");
        req.Proxy=null;req.AllowAutoRedirect=false;req.Timeout=req.ReadWriteTimeout=2000;req.Method="POST";req.ContentType="application/json";
        req.Headers["Origin"]=url;req.Headers["Authorization"]="Bearer "+match.Groups[2].Value;
        var bytes=Encoding.UTF8.GetBytes(js.Serialize(body));req.ContentLength=bytes.Length;
        using(var w=req.GetRequestStream())w.Write(bytes,0,bytes.Length);
        using(var response=req.GetResponse())
        using(var r=new StreamReader(response.GetResponseStream())){
            var reply=js.Deserialize<Map>(r.ReadToEnd());
            return Object.Equals(Field(reply,"ok"),true)?js.Serialize(reply["value"]):"{}";
        }
    }
    static int Main(string[] args){
        Console.InputEncoding=Console.OutputEncoding=new UTF8Encoding(false);
        try{Console.WriteLine(Dispatch(args));}catch{Console.WriteLine("{}");}
        return 0;
    }
}
