"""One-time Web Bloom import of historical checks and suspended licenses only."""
from contextlib import closing
from datetime import date
from pathlib import Path
import json,sqlite3,time,os,socket,secrets

ROOT=Path(__file__).resolve().parent
def require(ok,message):
    if not ok: raise ValueError(message)

def inventory(root):
    items=json.loads((root/'sites.json').read_text(encoding='utf-8-sig'))
    return {s['id']:s['domain'] for s in items}

def history(c):
    by_time={}
    for k,t,raw in c.execute('SELECT id,checked,data FROM checks ORDER BY seq'):
        x=json.loads(raw)
        require((k,t)==(x['id'],x['checked']),'Mismatched site or time in check history.')
        require((k,t) not in by_time,'Multiple readings at the same time. Review manually.')
        by_time[k,t]=x
    return by_time

def validate(data,root):
    ids=inventory(root)
    require(len(ids)==39 and data['sites']==ids,'Website lists differ. Review before migration.')
    rows={}
    for r in data['checks']:
        require(set(r)==set('id checked code expires ms detail status'.split()),'Invalid check fields.')
        k,t=r['id'],r['checked']
        require(k in ids and type(t) is int and 0<t<10**11 and (k,t) not in rows,'Invalid check identity.')
        require(all(r[f] is None or type(r[f]) is int for f in ('code','expires','ms')),'Invalid measurement.')
        require(r['status'] in ('attention','planned','online') and isinstance(r['detail'],str) and len(r['detail'])<=200,'Unexpected status.')
        rows[k,t]=r
    for k,(a,b,revoked) in data['licenses'].items():
        require(k in ids and type(revoked) is int and revoked==1 and date.fromisoformat(a)<date.fromisoformat(b),'Review license before migration.')
    return rows

def export(root):
    with closing(sqlite3.connect((root/'checks.sqlite3').as_uri()+'?mode=ro',uri=True)) as c:
        c.execute('BEGIN')
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Invalid source database.')
        for table in ('tickets','notes','profiles','actions','edits'):
            require(not c.execute('SELECT 1 FROM '+table+' LIMIT 1').fetchone(),'Review new '+table+' separately.')
        require(not c.execute("SELECT 1 FROM users WHERE role!='owner'").fetchone(),'Review client accounts separately.')
        data={'sites':inventory(root),'checks':list(history(c).values()),
              'licenses':{k:[a,b,r] for k,a,b,r in c.execute('SELECT id,start,end,revoked FROM licenses')}}
    validate(data,root)
    return data

def import_records(root,data,confirm):
    require((root/'VPS.mode').is_file(),'Place the two transfer files beside Start Dashboard.cmd on the VPS.')
    db=root/'checks.sqlite3'
    require(db.is_file(),'First start the VPS dashboard and set up your owner account, then close the dashboard.')
    incoming=validate(data,root)
    with closing(sqlite3.connect(db.as_uri()+'?mode=rw',uri=True,timeout=3)) as c:
        c.execute('BEGIN IMMEDIATE')
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Invalid destination database.')
        owners=c.execute("SELECT name FROM users WHERE role='owner' AND enabled=1").fetchall()
        require(len(owners)==1,'Set up the VPS owner first.')
        previous=history(c)
        for k in incoming.keys() & previous.keys():
            require(incoming[k]==previous[k],'Conflicting checks. No changes made.')
        new=sorted(incoming.keys()-previous.keys(),key=lambda v:v[1])
        add={}
        for k,lic in data['licenses'].items():
            current=c.execute('SELECT start,end,revoked FROM licenses WHERE id=?',(k,)).fetchone()
            require(not current or list(current)==lic,'License conflict for '+k+'. No changes made.')
            if not current:add[k]=lic
        print('Checks to add:',len(new),'   Suspended licenses to add:',len(add))
        if not new and not add:return 'Already up to date.'
        if not confirm():return 'Canceled. No changes made.'
        backup=root/('before-import-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4)+'.sqlite3')
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(backup)) as dest:
            src.backup(dest)
            require(dest.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Backup validation failed.')
        print('Private backup saved in the dashboard folder as',backup.name)
        # Keep newer readings first in the UI without renumbering existing records.
        for site_id in {k for k,t in new}:
            first=c.execute('SELECT min(checked) FROM checks WHERE id=?',(site_id,)).fetchone()[0]
            if first is not None:
                require(all(t<first for k,t in new if k==site_id),'Overlapping activity for '+site_id+'. Review manually.')
        base=min(c.execute('SELECT coalesce(min(seq),1) FROM checks').fetchone()[0],1)-len(new)
        c.executemany('INSERT INTO checks(seq,id,checked,data) VALUES (?,?,?,?)',
                      [(base+i,k,t,json.dumps(incoming[k,t])) for i,(k,t) in enumerate(new)])
        c.executemany('INSERT INTO licenses(id,start,end,revoked) VALUES (?,?,?,?)',[(k,*lic) for k,lic in add.items()])
        c.execute('INSERT INTO audit(ts,actor,detail) VALUES(?,?,?)',(int(time.time()),'VPS transfer',f'Imported {len(new)} checks and {len(add)} suspended licenses from laptop'))
        require(history(c)=={**previous,**incoming},'Check import verification failed.')
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Integrity check failed.')
        c.commit()
        return 'Import verified. Open Start Dashboard.cmd on the VPS.'

def main():
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        try:s.bind(('127.0.0.1',8740))
        except OSError:raise ValueError('Stop the full dashboard on port 8740 with Ctrl+C first. Leave the IIS controller on 8742 alone.')
        print('Import history and suspended licenses only. No passwords, logins or website changes.')
        data=json.loads((ROOT/'webbloom-records.json').read_text(encoding='utf8'))
        print(import_records(ROOT,data,lambda:input('Type IMPORT to continue or press Enter to cancel: ').strip()=='IMPORT'))
if __name__=='__main__':
    try:main()
    except Exception as error:
        print('Stopped:',error)
        raise SystemExit(1)
