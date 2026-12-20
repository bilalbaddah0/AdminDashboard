"""Create the isolated full dashboard add-on. No controller or laptop state is bundled."""
import hashlib, json, zipfile, sys, tempfile, subprocess
from pathlib import Path
root = Path(__file__).resolve().parent
runtime = root / 'python-3.13.17-embed-amd64.zip'
digest = '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
output = root/'WebBloom-Dashboard-VPS.zip'
folder = 'WebBloom-Dashboard'
assert hashlib.sha256(runtime.read_bytes()).hexdigest()==digest
sites=json.loads((root/'sites.json').read_text(encoding='utf-8-sig'))
assert len({s['id'] for s in sites})==len(sites)
assert json.loads((root/'Control/inventory.json').read_text(encoding='utf-8-sig'))==sites
files=['launch.py','server.py','monitor.py','access.py','portfolio.py','iis_bridge.py','sites.json']
files+=['public/'+p for p in 'index.html app.js style.css controls.css controls.js login.html login.js admin.css admin.js brand.svg sans.woff2 dmsans-OFL.txt'.split()]
files+=['public'+s['image'] for s in sites]
files+=['Control/'+p for p in 'WebBloom.dll WebBloom.deps.json WebBloom.runtimeconfig.json inventory.json'.split()]
files+=['Control/ui/'+p for p in 'index.html manage.js manage.css style.css brand.svg sans.woff2 dmsans-OFL.txt'.split()]
guide="""Web Bloom on your Windows VPS

Extract the whole WebBloom-Dashboard folder under C:\\Tools, outside all public websites.
Keep your existing WebBloom-IIS controller running separately. Leave its files untouched.
Run Start Dashboard.cmd in WebBloom-Dashboard. Keep its console open.
Use Chrome inside Remote Desktop at http://127.0.0.1:8740/ and set up your owner login.
Complete first setup immediately on a trusted single-administrator machine.
Use the navigation button in the upper left if the sidebar is collapsed.
Open Overview, select Connect IIS and enter the current code from the controller on this VPS.
The 8742 manager window stays available. No SSH or tunnel is required on the same VPS.
The 8741 manager handles local drafts. Use Overview or Websites for live batch actions.
IIS connected means live changes are possible. Review the selected names before confirmation.
Run Check status to take the first set of HTTPS measurements from the VPS.
No IP or firewall changes are needed. Keep ports 8740, 8741 and 8742 private.

This workspace starts fresh. Owner, users, licenses, notes, activity, monitoring history
and local drafts are independent of the laptop. Only the IIS site state is shared through
the existing controller. Never share checks.sqlite3, passwords or a controller code.
To stop this dashboard, press Ctrl+C in the dashboard console. Leave the IIS controller alone.
Keep the extracted folder to retain your data. Do not extract on top of an existing workspace.
Requires the ASP.NET Core 10 runtime already used by WebBloom-IIS. Python is bundled.
"""
launcher=r"""@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Web Bloom - Full dashboard (8740)
echo Web Bloom dashboard on this VPS
echo Open http://127.0.0.1:8740/ inside Remote Desktop. Keep this window open.
if not exist "runtime\python.exe" goto missing
if not exist "Control\WebBloom.dll" goto missing
if exist "Control\IIS.mode" goto missing
"runtime\python.exe" -B -X utf8 launch.py
if errorlevel 1 pause
exit /b
:missing
echo Extract the complete dashboard ZIP to its own folder, separate from the IIS controller.
pause
exit /b 1
"""
def build():
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
        def emit(path,data):
            assert not Path(path).is_absolute() and '..' not in Path(path).parts
            out.writestr(folder+'/'+path,data)
        with zipfile.ZipFile(runtime) as z:
            for p in z.namelist():
                data=z.read(p)
                if p=='python313._pth':data+=b'..\r\n'
                emit('runtime/'+p,data)
        for name in files:
            assert (root/name).resolve().is_relative_to(root)
            payload=(root/name).read_bytes()
            if name in ('public/index.html','public/login.html','public/app.js'):
                payload=payload.replace(b'Local workspace',b'VPS workspace').replace(b'Local server',b'VPS dashboard')
            if name=='public/login.js':
                payload=payload.replace(b'Sign in to your Web Bloom workspace.',b'Sign in with your VPS dashboard account.').replace(b'Save your password securely. There is no email recovery.',b'This VPS has its own account. Your laptop login and records stay separate.')
            emit(name,payload)
        emit('VPS.mode','VPS dashboard\n')
        emit('Start Dashboard.cmd',launcher.replace('\n','\r\n'))
        emit('README.txt',guide.replace('\n','\r\n'))
def test():
    with tempfile.TemporaryDirectory(dir=root) as tmp,zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert not any(any(x in name.lower() for x in ('local-data','checks.sqlite','iis-data','iis.mode','.env','session.txt')) for name in z.namelist())
        z.extractall(tmp)
        work=Path(tmp)/folder
        py=work/'runtime/python.exe'
        for f in ['public/app.js','public/login.js','public/controls.js','public/admin.js','Control/ui/manage.js']:
            subprocess.run(['node','--check',f],cwd=work,check=True)
        subprocess.run([str(py),'-B','-X','utf8','-c','import launch;print(launch.URL);import server;assert server.ROOT.joinpath("VPS.mode").is_file()'],cwd=work,check=True)
        subprocess.run([str(py),'-B','-X','utf8',str(root/'test_dashboard.py')],cwd=work,check=True)
        subprocess.run(['dotnet','Control/WebBloom.dll','--test'],cwd=work,check=True)
        print('Verified archive, bundled runtime, %d sites and static assets.'%len(sites))
if __name__=='__main__':
    build()
    test()
    print(output,output.stat().st_size)
