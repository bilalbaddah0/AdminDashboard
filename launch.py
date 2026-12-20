"""Start the local console once and open it in the default browser."""
import http.client
import json
import webbrowser,subprocess,shutil,time
from pathlib import Path
import server

URL = f"http://{server.BASE}:{server.PORT}/"

def running():
    connection = http.client.HTTPConnection(server.BASE, server.PORT, timeout=3)
    try:
        connection.request("GET", "/api/session")
        response = connection.getresponse()
        if response.status != 200:
            return False
        data = json.loads(response.read(2_000_000))
        return "setup" in data and "authenticated" in data
    except (OSError, http.client.HTTPException, KeyError, TypeError, ValueError):
        return False
    finally:
        connection.close()

if __name__ == "__main__":
    def manager_ready():
        client=http.client.HTTPConnection('127.0.0.1',8741,timeout=2)
        try:
            client.request('GET','/manage.js')
            response=client.getresponse()
            return response.status==200 and b'/api/manager' in response.read(80000)
        except (OSError,ValueError,KeyError,http.client.HTTPException):
            return False
        finally:
            client.close()
    if not manager_ready():
        manager=Path(__file__).resolve().parent/'Control'/'WebBloom.dll'
        process=subprocess.Popen([shutil.which('dotnet') or 'dotnet',str(manager)],cwd=manager.parent,creationflags=subprocess.CREATE_NO_WINDOW)
        for attempt in range(50):
            if manager_ready() or process.poll() is not None:break
            time.sleep(0.15)
        if not manager_ready():print('Local manager unavailable. Check .NET 10 and port 8741.')
    if running():
        webbrowser.open(URL)
    else:
        try:
            server.serve(open_browser=True,refresh=not (server.ROOT/"VPS.mode").is_file())
        finally:
            if 'process' in globals() and process.poll() is None:
                process.terminate()

