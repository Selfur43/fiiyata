"""Transactional SQLite persistence. Keep source files and auditable rows."""
import json,sqlite3,hashlib,os
DB_PATH=os.environ.get('PURCHASING_DB','purchasing.sqlite')

def connect(path=None):
    conn=sqlite3.connect(path or DB_PATH,timeout=30)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('CREATE TABLE IF NOT EXISTS sources (filename TEXT PRIMARY KEY, sha256 TEXT, imported_at TEXT DEFAULT CURRENT_TIMESTAMP, record_count INTEGER)')
    conn.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, filename TEXT, kind TEXT, material_no TEXT, material_name TEXT, supplier TEXT, payload TEXT)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_record_no ON records(material_no)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_record_kind ON records(kind)')
    from schema_memory import ensure
    ensure(conn)
    return conn

def save_records(rows,filename,content=None,path=None):
    digest=hashlib.sha256(content).hexdigest() if content is not None else ''
    conn=connect(path)
    try:
        with conn:
            conn.execute('DELETE FROM records WHERE filename=?',(filename,))
            conn.executemany('INSERT INTO records(filename,kind,material_no,material_name,supplier,payload) VALUES (?,?,?,?,?,?)',[
                (filename,r.get('kind',''),r.get('material_no',''),r.get('material_name',''),r.get('supplier',''),json.dumps(r,ensure_ascii=False,default=str)) for r in rows])
            conn.execute('INSERT OR REPLACE INTO sources(filename,sha256,record_count) VALUES (?,?,?)',(filename,digest,len(rows)))
    finally:conn.close()
    return len(rows)

def all_records(path=None):
    with connect(path) as conn:return [json.loads(x[0]) for x in conn.execute('SELECT payload FROM records ORDER BY id')]

def sources(path=None):
    with connect(path) as conn:return [dict(zip(['filename','record_count','imported_at'],x)) for x in conn.execute('SELECT filename,record_count,imported_at FROM sources ORDER BY filename')]

def delete_source(filename,path=None):
    with connect(path) as conn:
        conn.execute('DELETE FROM records WHERE filename=?',(filename,))
        conn.execute('DELETE FROM sources WHERE filename=?',(filename,))
