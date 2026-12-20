using System.Net;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.IO.Compression;
using System.Text;

record Request(string Action,string Id,string? Confirm=null,string? Name=null,string? Message=null,string? Style=null,string? Version=null);
record Entry(string Id,string Name,string Domain,string State,string Version,string? Message=null,string? Style=null,string? Backup=null);
record Shop(string id,string name,string domain,string iis);
record Change(string Name,string Action,DateTimeOffset Time);
record State(Dictionary<string,Entry> Items,List<Change> Events);
class Blocked(string text):Exception(text);
class Store {
    readonly string path;
    readonly Iis? iis;
    readonly Dictionary<string,Shop> shops;
    readonly string db;
    State data;
    public Store(string path,Iis? adapter) {
        this.path=path;
        iis=adapter;
        Directory.CreateDirectory(path);
        db=Path.Combine(path,"state.json");
        data=File.Exists(db)?JsonSerializer.Deserialize<State>(File.ReadAllText(db))!:new([],[]);
        shops=JsonSerializer.Deserialize<Shop[]>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,"inventory.json")))!.ToDictionary(x=>x.id);
        if(shops.Count!=39) throw new InvalidDataException();
    }
    public static string Revision()=>Guid.NewGuid().ToString("N");
    Dictionary<string,Entry> Read(){
        var entries = new Dictionary<string,Entry>(data.Items);
        if(iis==null)return entries;
        var list=iis.List();
        foreach(var shop in shops.Values){
            entries.TryAdd(shop.id,new(shop.id,shop.name,shop.domain,"unmatched",""));
        }
        foreach(var item in entries.Values.ToArray()){
            shops.TryGetValue(item.Id,out var shop);
            var actual=Iis.Match(item,shop,list);
            var state=actual?.State??"unmatched";
            if(item.State=="deleted" && state=="paused" && !actual!.Auto)state="deleted";
            entries[item.Id]=item with {State=state,Version=item.Version.Split('|')[0]+"|"+actual?.Fingerprint+"|"+state};
        }
        return entries;
    }
    public object Snapshot(bool readOnly=false,object? monitored=null)=>new {readOnly,monitored,iis=iis!=null,items=Read().Values.OrderBy(i=>i.Name).ToArray(),events=data.Events.ToArray()};
    public void Apply(Request r){
        if(r.Id==null || !Regex.IsMatch(r.Id,@"\A[a-z][a-z0-9-]{1,38}[a-z0-9]\z") ||
           Regex.IsMatch(r.Id,@"^(aux|nul|con|prn|com[0-9]|lpt[0-9])$"))throw new Blocked("Use 3–40 lowercase letters, numbers or dashes. Begin with a letter.");
        var items=Read();
        Entry next;
        if(r.Action=="create"){
            var name=r.Name?.Trim()??"";
            var message=r.Message?.Trim()??"";
            if(name.Length is <2 or >70 || message.Length is <1 or >280 || r.Style is not ("ocean" or "orchid" or "forest"))
                throw new Blocked("Check the website title, message and theme.");
            if(items.ContainsKey(r.Id)||shops.ContainsKey(r.Id)||shops.Values.Any(x=>x.domain.Split('.')[0]==r.Id))
                throw new Blocked("This address is reserved. Restore the site from Trash or choose a different address.");
            var domain=iis==null?"/preview/"+r.Id:"wb-"+r.Id+".localhost";
            next=new(r.Id,name,domain,"running",Revision(),message,r.Style);
            if(iis!=null){
                if(r.Confirm!=domain)throw new Blocked("Confirm the exact staging hostname.");
                iis.Create(next,Page(next));
            }
        }else{
            if(!items.TryGetValue(r.Id,out var item) || item.Version!=r.Version)throw new Blocked("This record changed. Refresh and review it again.");
            if(r.Action is not ("pause" or "resume") && r.Confirm!=item.Id)throw new Blocked("Enter the exact site ID.");
            var target=(item.State,r.Action) switch{
                ("running","pause")=>"paused",("paused","resume")=>"running",
                ("running" or "paused","delete")=>"deleted",("deleted","restore")=>"paused",
                _ =>throw new Blocked("That operation is unavailable for this site.")
            };
            next=item with {State=target,Version=Revision()};
            shops.TryGetValue(item.Id,out var shop);
            if(r.Action=="delete"){
                var file=item.Id+"-"+next.Version+".zip";
                var dest=Path.Combine(path,file);
                var binding=iis?.Verify(item,shop);
                if(binding!=null && item.State!="paused")throw new Blocked("Pause the IIS site before moving it to Trash.");
                using(var zip=ZipFile.Open(dest,ZipArchiveMode.Create)){
                    using(var writer=new StreamWriter(zip.CreateEntry("record.json").Open()))writer.Write(JsonSerializer.Serialize(new {item,binding}));
                    if(binding!=null)Archive(zip,binding.Folder,binding.Folder);
                    else using(var writer=new StreamWriter(zip.CreateEntry("index.html").Open()))writer.Write(Page(item));
                }
                using(var zip=ZipFile.OpenRead(dest)){
                    if(zip.Entries.Count<2)throw new Blocked("Backup was empty. No deletion performed.");
                    foreach(var e in zip.Entries){using var stream=e.Open();stream.CopyTo(Stream.Null);}
                }
                next=next with {Backup=file};
            }
            if(iis!=null)iis.Change(item,shop,r.Action);
        }
        var updated=new State(new(data.Items){[next.Id]=next},[new(next.Name,r.Action,DateTimeOffset.UtcNow),..data.Events.Take(199)]);
        File.WriteAllText(db+".tmp",JsonSerializer.Serialize(updated));
        File.Move(db+".tmp",db,true);
        data=updated;
    }
    static void Archive(ZipArchive zip,string root,string folder){
        if((File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)throw new Blocked("Linked folders cannot be archived.");
        foreach(var path in Directory.EnumerateFileSystemEntries(folder)){
            var flags=File.GetAttributes(path);
            if((flags&FileAttributes.ReparsePoint)!=0)throw new Blocked("Linked files cannot be archived.");
            if((flags&FileAttributes.Directory)!=0)Archive(zip,root,path);
            else zip.CreateEntryFromFile(path,"files/"+Path.GetRelativePath(root,path).Replace('\\','/'));
        }
    }
    public (int,string) Preview(string id){
        if(iis!=null || !data.Items.TryGetValue(id,out var item) || item.State=="deleted")return (404,"Website not found");
        if(item.State=="paused")return (503,"This website is temporarily paused.");
        return (200,Page(item));
    }
    static string Page(Entry entry){
        var title=WebUtility.HtmlEncode(entry.Name);
        var message=WebUtility.HtmlEncode(entry.Message);
        var color=entry.Style switch{"forest"=>"#145842","orchid"=>"#7125ae",_=>"#174ec4"};
        return $$"""
        <!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <title>{{title}}</title><style>
        *{box-sizing:border-box}body{margin:0;background:{{color}};color:white;font:18px/1.5 system-ui}
        main{min-height:100vh;display:grid;align-content:center;padding:10vw;position:relative;overflow:hidden}
        main:before{content:'';position:absolute;right:-12vw;top:-12vw;width:50vw;height:50vw;border-radius:50%;border:1px solid #ffffff50;box-shadow:0 0 0 6vw #ffffff12,0 0 0 12vw #ffffff0c,0 0 0 18vw #ffffff09}
        h1{font-size:clamp(3rem,10vw,10rem);line-height:.98;letter-spacing:-.07em;margin:0;max-width:12ch;overflow-wrap:anywhere}
        p{max-width:38ch;font-size:clamp(1.2rem,2.5vw,2rem);opacity:.88;overflow-wrap:anywhere}
        </style></head><body><main><h1>{{title}}</h1><p>{{message}}</p></main></body></html>
        """;
    }
}
