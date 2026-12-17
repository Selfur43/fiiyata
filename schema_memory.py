"""Only user-approved mappings persist; no silent learning."""
import sqlite3
from semantic_mapper import norm, ALIASES

def ensure(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS schema_memory (header TEXT PRIMARY KEY, field TEXT NOT NULL)')

def approve(conn,header,field):
    if field not in ALIASES:raise ValueError('Unknown semantic field')
    ensure(conn)
    conn.execute('INSERT OR REPLACE INTO schema_memory VALUES (?,?)',(norm(header),field))
    conn.commit()

def approved(conn):
    ensure(conn)
    return dict(conn.execute('SELECT header,field FROM schema_memory'))
