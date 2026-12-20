using System.Diagnostics;
using System.Text.Json;
using System.Security.Cryptography;
using System.Net;
using System.Security.Principal;

var root = AppContext.BaseDirectory;
var iis = args.Contains("--iis") || File.Exists(Path.Combine(root,"IIS.mode"));
var reviewOnly=iis && !args.Contains("--enable-changes");
var test = args.Contains("--test");
if (iis && test) throw new Exception("Tests never use IIS.");
if (test) { Tests.Run(); return; }
if (iis && (!OperatingSystem.IsWindows() || !new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator)))
    throw new Exception("Start the IIS console as an administrator on the VPS.");
var port = iis ? 8742 : 8741;
var host = $"127.0.0.1:{port}";
var origin = "http://" + host;
var key = iis ? Convert.ToHexString(RandomNumberGenerator.GetBytes(32)) : "";
var store = new Store(Path.Combine(root, iis ? "iis-data" : "local-data"),iis ? new Iis() : null);
var builder = WebApplication.CreateSlimBuilder(new WebApplicationOptions {ContentRootPath=root, Args=[]});
builder.Configuration.Sources.Clear();
builder.Logging.ClearProviders();
builder.WebHost.ConfigureKestrel(o => {
    o.Listen(IPAddress.Loopback,port);
    o.Limits.MaxRequestBodySize=4096;
    o.AddServerHeader=false;
});
var app=builder.Build();
app.Use(async (ctx,next)=>{
    var req=ctx.Request;
    var h=ctx.Response.Headers;
    h.CacheControl="no-store";
    h["Content-Security-Policy"]="default-src 'none'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";
    h["Referrer-Policy"]="no-referrer";
    h["X-Content-Type-Options"]="nosniff";
    if(req.Host.Value!=host || (req.Path.StartsWithSegments("/api") &&
        (req.Headers["X-WebBloom"]!="manager" || (iis && req.Headers["X-Session"]!=key) ||
         (req.Method=="POST" && (req.Headers.Origin!=origin || !req.HasJsonContentType()))))){
        ctx.Response.StatusCode=403;return;
    }
    if(reviewOnly && req.Method=="POST"){ctx.Response.StatusCode=403;return;}
    if(!iis && !req.Path.StartsWithSegments("/preview") && (req.Path=="/" || req.Path.StartsWithSegments("/api"))){
        if(!req.Cookies.TryGetValue("wbAdmin",out var session) || !System.Text.RegularExpressions.Regex.IsMatch(session,@"\A[a-zA-Z0-9_-]{48}\z")){
            if(req.Path=="/")ctx.Response.Redirect("http://127.0.0.1:8740/");else ctx.Response.StatusCode=401;return;
        }
        try{
            using var client=new HttpClient(new HttpClientHandler{UseProxy=false,AllowAutoRedirect=false,UseCookies=false}){Timeout=TimeSpan.FromSeconds(3)};
            client.DefaultRequestHeaders.Add("Cookie","wbAdmin="+session);
            var access=await client.GetFromJsonAsync<JsonElement>("http://127.0.0.1:8740/api/session");
            if(!access.GetProperty("owner").GetBoolean()){ctx.Response.StatusCode=403;return;}
            if(req.Method=="GET" && req.Path=="/api/manager"){
                var catalog=await client.GetFromJsonAsync<JsonElement>("http://127.0.0.1:8740/api/sites");
                if(!catalog.GetProperty("user").GetProperty("admin").GetBoolean()){ctx.Response.StatusCode=403;return;}
                ctx.Items["monitored"]=catalog.GetProperty("items").EnumerateArray().Select(site=>{
                    var h=site.GetProperty("history");
                    return new {
                        id=site.GetProperty("id"),name=site.GetProperty("name"),domain=site.GetProperty("domain"),
                        kind=site.GetProperty("profile").GetProperty("kind"),state="monitored",
                        health=h.GetArrayLength()==0?"pending":h[0].GetProperty("status").GetString(),
                        checkedAt=h.GetArrayLength()==0?0:h[0].GetProperty("checked").GetInt64()
                    };
                }).ToArray();
            }
        }catch{ctx.Response.StatusCode=503;return;}
    }
    try { await next(); }
    catch (Blocked e){ctx.Response.StatusCode=409;await ctx.Response.WriteAsJsonAsync(new {error=e.Message});}
    catch (Microsoft.AspNetCore.Http.BadHttpRequestException){ctx.Response.StatusCode=400;}
    catch(Exception e){Console.Error.WriteLine(e.Message);ctx.Response.StatusCode=500;await ctx.Response.WriteAsJsonAsync(new {error="Operation incomplete. Refresh and inspect the server console before retrying."});}
});
foreach(var (file,kind) in new Dictionary<string,string>{
    ["index.html"]="text/html; charset=utf-8",["manage.js"]="text/javascript",["manage.css"]="text/css",
    ["style.css"]="text/css",["sans.woff2"]="font/woff2",["brand.svg"]="image/svg+xml"})
    app.MapGet(file=="index.html"?"/":"/"+file,()=>Results.File(Path.Combine(root,"ui",file),kind));
app.MapGet("/api/manager",(HttpContext ctx)=>{lock(store) return Results.Json(store.Snapshot(reviewOnly,ctx.Items["monitored"]));});
app.MapPost("/api/manager",(Request request)=>{lock(store){store.Apply(request);return Results.Ok(new {saved=true});}});
if(!iis)app.MapGet("/preview/{id}",(string id)=>{
    lock(store){
        var (status,body)=store.Preview(id);
        return Results.Content(body,"text/html; charset=utf-8",statusCode:status);
    }
});
await app.StartAsync();
Console.WriteLine($"Web Bloom {(iis ? "IIS" : "Local")} at {origin}. Close this window to stop.");
if(iis)Console.WriteLine("Private IIS session code for your owner dashboard: "+key);
if(iis || args.Contains("--open")){
    try { Process.Start(new ProcessStartInfo(origin+"/" + (iis?"#session="+key:"")) {UseShellExecute=true}); }
    catch {Console.WriteLine("Open the address above in a modern browser.");if(iis) Console.WriteLine("Private session code: "+key);}
}
await app.WaitForShutdownAsync();
