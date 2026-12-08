import json,os,sqlite3
from contextlib import contextmanager
from economy import seed
PG=bool(os.getenv("DATABASE_URL"))
def connect():
    if PG:
        import psycopg
        return psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=10)
    if os.getenv("RENDER"): raise RuntimeError("DATABASE_URL requerida en Render")
    return sqlite3.connect(os.getenv("LOCAL_DB","demo.sqlite"),timeout=20)
@contextmanager
def transaction():
    db=connect();cur=db.cursor()
    try:
        if PG:cur.execute("SELECT pg_advisory_xact_lock(92471035)")
        else:cur.execute("BEGIN IMMEDIATE")
        cur.execute("CREATE TABLE IF NOT EXISTS rewards_demo (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        cur.execute("SELECT payload FROM rewards_demo WHERE id=1");row=cur.fetchone()
        d=json.loads(row[0]) if row else seed()
        from programs import migrate
        migrate(d)
        from catalog import populate
        populate(d)
        from learning import init
        init(d)
        yield d
        data=json.dumps(d,separators=(",",":"))
        if row and data!=row[0]:
            from economy import now
            cur.execute("CREATE TABLE IF NOT EXISTS rewards_backup (day TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            sql="INSERT INTO rewards_backup(day,payload) VALUES(?,?) ON CONFLICT(day) DO NOTHING"
            cur.execute(sql.replace("?","%s") if PG else sql,(now()[:10],row[0]))
        if not row or data!=row[0]:
            sql="INSERT INTO rewards_demo(id,payload) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload"
            cur.execute(sql.replace("?","%s") if PG else sql,(data,))
        db.commit()
    except BaseException:db.rollback();raise
    finally:db.close()
