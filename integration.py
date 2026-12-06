"""Bounded read-only connection to the fictional demo schema. Never expose credentials."""
import os, time, threading, ssl
from urllib.parse import urlsplit
import psycopg
from psycopg.rows import dict_row
_lock=threading.Lock()
_cached=None
_expires=0.0
def snapshot():
    global _cached,_expires
    with _lock:
        now=time.monotonic()
        if now<_expires:
            return _cached
        try:
            url=os.environ.get("HB_DEMO_DATABASE_URL","")
            u=urlsplit(url)
            if u.scheme not in ("postgresql","postgres") or not u.hostname or not u.hostname.endswith(".neon.tech") or u.username!="hb_demo_reader" or u.path!="/humanbridge":
                raise ValueError("Database configuration unavailable")
            ca=ssl.get_default_verify_paths().cafile
            if not ca or not os.path.isfile(ca):
                raise ValueError("Trusted CA bundle unavailable")
            with psycopg.connect(url,sslmode="verify-full",sslrootcert=ca,connect_timeout=5,options="-c default_transaction_read_only=on -c statement_timeout=3000",row_factory=dict_row) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id,title,demo_state FROM hb_demo.modules WHERE NOT operations_enabled ORDER BY id LIMIT 9")
                    modules=cur.fetchall()
                    cur.execute("SELECT id,title,goal_cents,simulated_cents,currency FROM hb_demo.campaigns WHERE fictional ORDER BY id LIMIT 3")
                    campaigns=cur.fetchall()
                    cur.execute("SELECT id,category,title,scope FROM hb_demo.partner_directory WHERE fictional AND NOT commercial_enabled ORDER BY id LIMIT 6")
                    partners=cur.fetchall()
                    if len(modules)!=9 or len(campaigns)!=3 or len(partners)!=6:
                        raise ValueError("Unexpected demo snapshot")
            _cached={"source":"postgresql","fictional":True,"financial_operations_enabled":False,"modules":modules,"campaigns":campaigns,"partners":partners}
            _expires=time.monotonic()+300
        except Exception:
            _cached=None
            _expires=time.monotonic()+60
        return _cached
