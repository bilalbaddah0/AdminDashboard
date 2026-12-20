using System.Diagnostics;
using System.Xml.Linq;
using System.Security.Cryptography;
using System.Text;

record Binding(string Name,string Id,string[] Hosts,string Folder,string State,bool Auto,bool Simple){
    public string Fingerprint=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(
        string.Join("\n",Name,Id,string.Join(",",Hosts),Folder,State,Auto,Simple))));
}
class Iis{
    static readonly string cmd=Path.Combine(Environment.SystemDirectory,"inetsrv","appcmd.exe");
    static readonly string staging=@"C:\Sites\WebBloomStaging";
    static string Run(params string[] args){
        var psi=new ProcessStartInfo(cmd){UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true};
        foreach(var a in args)psi.ArgumentList.Add(a);
        using var p=Process.Start(psi)??throw new Blocked("IIS tools are unavailable.");
        var result=p.StandardOutput.ReadToEndAsync();
        var error=p.StandardError.ReadToEndAsync();
        if(!p.WaitForExit(15000)){
            p.Kill();
            throw new Blocked("IIS timed out. Refresh to check the current state.");
        }
        if(p.ExitCode!=0){
            Console.Error.WriteLine(error.Result);
            throw new Blocked("IIS could not complete the operation. Refresh and check the IIS configuration.");
        }
        return result.Result;
    }
    public List<Binding> List(){
        
        var sites=XDocument.Parse(Run("list","site","/config","/xml"));
        var result=new List<Binding>();
        foreach(var v in sites.Descendants("SITE")){
            var name=(string?)v.Attribute("SITE.NAME")??"";
            var site=sites.Descendants("site").SingleOrDefault(x=>(string?)x.Attribute("name")==name);
            if(site==null)continue;
            var apps=site.Elements("application").ToArray();
            var dirs=apps.SelectMany(x=>x.Elements("virtualDirectory")).ToArray();
            var folder=(string?)dirs.FirstOrDefault()?.Attribute("physicalPath")??"";
            var bindings=site.Descendants("binding").Select(x=>(string?)x.Attribute("bindingInformation")??"").ToArray();
            var state=((string?)v.Attribute("state")) switch{"Started"=>"running","Stopped"=>"paused",_=>"unmatched"};
            var simple=apps.Length==1 && dirs.Length==1 && (string?)apps[0].Attribute("path")=="/" && (string?)dirs[0].Attribute("path")=="/";
            result.Add(new(name,(string?)v.Attribute("SITE.ID")??"",bindings,folder,state,
                (bool?)site.Attribute("serverAutoStart")??true,simple));
        }
        return result;
    }
    public static Binding? Match(Entry e,Shop? shop,List<Binding> sites){
        var matches=sites.Where(s=>s.Hosts.Any(h=>h.EndsWith(":"+e.Domain,StringComparison.OrdinalIgnoreCase))).ToArray();
        if(matches.Length!=1)return null;
        var b=matches[0];
        if(!System.Text.RegularExpressions.Regex.IsMatch(b.Name,@"^[a-zA-Z0-9][a-zA-Z0-9_. -]{0,100}$")||!b.Simple||!int.TryParse(b.Id,out _)||b.Hosts.Any(h=>!h.EndsWith(":"+e.Domain,StringComparison.OrdinalIgnoreCase)))return null;
        if(shop!=null){
            if(shop.id!=e.Id || shop.domain!=e.Domain || (shop.iis!="" && b.Name!=shop.iis))return null;
            var root=@"C:\Sites\BusinessWebsites\"+e.Id;
            if(!new[]{root,root+@"\publish",root+@"\site"}.Contains(b.Folder.TrimEnd('\\'),StringComparer.OrdinalIgnoreCase))return null;
        }else if(e.Domain!="wb-"+e.Id+".localhost" || b.Name!="WebBloom-"+e.Id || b.Folder!=Path.Combine(staging,e.Id)
            ||b.Hosts.Any(h=>h!="127.0.0.1:80:"+e.Domain))return null;
        if(sites.Any(s=>s.Id!=b.Id && s.Folder.TrimEnd('\\').Equals(b.Folder.TrimEnd('\\'),StringComparison.OrdinalIgnoreCase)))return null;
        return b;
    }
    public Binding Verify(Entry e,Shop? shop){
        var b=Match(e,shop,List());
        if(b==null||e.Version.Split('|').ElementAtOrDefault(1)!=b.Fingerprint)
            throw new Blocked("IIS binding or state changed. Refresh and review this website again.");
        for(var d=new DirectoryInfo(b.Folder);d!=null;d=d.Parent)
            if(!d.Exists || (d.Attributes&FileAttributes.ReparsePoint)!=0)throw new Blocked("Unexpected site directory.");
        return b;
    }
    public void Change(Entry e,Shop? shop,string action){
        var b=Verify(e,shop);
        if(action is "delete" or "restore"){
            if(b.State!="paused"||b.Auto)throw new Blocked("Pause in Web Bloom first to disable automatic startup.");
            return; // Recoverable soft delete retains the stopped IIS registration, bindings and files.
        }
        bool start=action=="resume";
        if(!start && action!="pause")throw new Blocked("Unknown IIS action.");
        var desired=start?"running":"paused";
        var identifier=b.Name;
        try{
            Run("set","site",identifier,"/serverAutoStart:"+(start?"true":"false"));
            var current=Match(e,shop,List());
            if(current?.Id!=b.Id)throw new Blocked("IIS identity changed.");
            if(current.State!=desired)Run(start?"start":"stop","site",identifier);
            var last=Match(e,shop,List());
            if(last?.Id!=b.Id||last.State!=desired||last.Auto!=start)throw new Blocked("IIS has not confirmed the change. Refresh its state.");
        }catch{
            var current=Match(e,shop,List());
            if(current?.Id==b.Id && current.State==b.State && current.Auto!=b.Auto)
                Run("set","site",identifier,"/serverAutoStart:"+(b.Auto?"true":"false"));
            throw;
        }
    }
    public void Create(Entry e,string html){
        var name="WebBloom-"+e.Id;
        var folder=Path.Combine(staging,e.Id);
        if(List().Any(x=>x.Name.Equals(name,StringComparison.OrdinalIgnoreCase)||x.Hosts.Any(h=>h.EndsWith(":"+e.Domain,StringComparison.OrdinalIgnoreCase)))||Directory.Exists(folder)||File.Exists(folder))
            throw new Blocked("Staging address, folder or site already exists.");
        if(!Directory.Exists(@"C:\Sites") || (File.GetAttributes(@"C:\Sites")&FileAttributes.ReparsePoint)!=0 ||
           (Directory.CreateDirectory(staging).Attributes&FileAttributes.ReparsePoint)!=0)
            throw new Blocked("Staging folder is unavailable.");
        Directory.CreateDirectory(folder);
        using(var stream=new FileStream(Path.Combine(folder,"index.html"),FileMode.CreateNew))
        using(var writer=new StreamWriter(stream))writer.Write(html);
        Run("add","site","/name:"+name,"/bindings:http/127.0.0.1:80:"+e.Domain,"/physicalPath:"+folder);
        if(Match(e,null,List())?.State!="running")throw new Blocked("Inspect the new staging site in IIS before retrying.");
    }
}
