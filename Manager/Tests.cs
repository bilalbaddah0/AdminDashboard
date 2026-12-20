using System.IO.Compression;
class Tests{
    public static void Run(){
        var tmp=Directory.CreateTempSubdirectory("webbloom-");
        try{
            var store=new Store(tmp.FullName,null);
            void Assert(bool result){if(!result)throw new Exception("Unexpected result");}
            void Reject(Request r){try{store.Apply(r);throw new Exception("Allowed invalid action");}catch(Blocked){}}
            var create=new Request("create","sample-shop",null,"Sample <test>","A local site","ocean");
            Reject(create with {Id="../test"});
            Reject(create with {Id="artisaura"});
            Reject(create with {Id="kanafarr"});
            store.Apply(create);
            Reject(create);
            Assert(store.Preview(create.Id).Item2.Contains("&lt;test&gt;"));
            Entry Read()=>System.Text.Json.JsonSerializer.Deserialize<State>(File.ReadAllText(Path.Combine(tmp.FullName,"state.json")))!.Items[create.Id];
            var pause=new Request("pause",create.Id,create.Id,Version:Read().Version);
            Reject(pause with {Action="delete",Confirm="another"});
            Reject(pause with {Version="stale"});
            store.Apply(pause);
            Assert(store.Preview(create.Id).Item1==503);
            store.Apply(pause with {Action="resume",Version=Read().Version});
            store.Apply(pause with {Confirm=null,Version=Read().Version});
            Assert(store.Preview(create.Id).Item1==503);
            store.Apply(pause with {Action="resume",Confirm=null,Version=Read().Version});
            Reject(pause);
            Assert(store.Preview(create.Id).Item1==200);
            store.Apply(pause with {Action="delete",Version=Read().Version});
            Assert(store.Preview(create.Id).Item1==404);
            using(var zip=ZipFile.OpenRead(Path.Combine(tmp.FullName,Read().Backup!)))Assert(zip.GetEntry("index.html")!=null);
            store=new Store(tmp.FullName,null);
            store.Apply(pause with {Action="restore",Version=Read().Version});
            Assert(store.Preview(create.Id).Item1==503);
            var shop=new Shop("artisaura","Artisaura","artisaura.duckdns.org","ArtisanArtisaura");
            var entry=new Entry(shop.id,shop.name,shop.domain,"unmatched","");
            var good=new Binding(shop.iis,"4",["*:443:"+shop.domain],@"C:\Sites\BusinessWebsites\artisaura\publish","running",true,true);
            Assert(Iis.Match(entry,shop,[good])==good);
            Assert(Iis.Match(entry,shop,[good,good])==null);
            Assert(Iis.Match(entry,shop,[good with {Folder=@"C:\Sites\Other"}])==null);
            Assert(Iis.Match(entry,shop,[good with {Hosts=["*:443:"+shop.domain,"*:80:other"]}])==null);
            var plain=new Shop("icon-tripoli","Icon Tripoli","icon-tripoli.duckdns.org","");
            var plainEntry=new Entry(plain.id,plain.name,plain.domain,"unmatched","");
            var site=new Binding("icon-tripoli","40",["*:80:"+plain.domain,"*:443:"+plain.domain],@"C:\Sites\BusinessWebsites\icon-tripoli\site","running",true,true);
            Assert(Iis.Match(plainEntry,plain,[site])==site);
            Assert(Iis.Match(plainEntry,plain,[site with {Folder=@"C:\Sites\BusinessWebsites\icon-tripoli\other"}])==null);
            Assert(Iis.Match(plainEntry,plain,[site with {Folder=@"C:\Sites\BusinessWebsites\vanomode-lb\site"}])==null);
            Console.WriteLine("Passed lifecycle, recovery, input, stale state and IIS identity checks.");
        }finally{tmp.Delete(true);}
    }
}
