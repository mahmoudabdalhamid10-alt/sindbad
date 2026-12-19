"""Run Sindbad locally for the demo - تشغيل سندباد محليا.

Called by تشغيل سندباد.bat (Windows) or START.bat, and it can be run directly:

    venv\\Scripts\\python.exe local_runner.py

What it does:
  1. forces the local SQLite database file (sindbad.db) in this folder and ignores DATABASE_URL,
     so no Neon connection and no internet are needed;
  2. builds the tables and the 120 demo products, and adds a local admin account plus a little
     demo activity so the personalised recommender row has something to learn from;
  3. starts the server on http://127.0.0.1:8000 and opens the browser as soon as it answers.
"""
import os
import socket
import sys
import threading
import time
import webbrowser
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8000
ADMIN_EMAIL = 'admin@sindbad.com'
ADMIN_PASSWORD = 'admin1234'
DEMO_BUYER = 'buyer@sindbad.com'


def say(text=''):
    print(text, flush=True)


def configure():
    """Local run: always the bundled SQLite file, never the cloud database."""
    os.environ.pop('DATABASE_URL', None)
    os.environ.setdefault('SINDBAD_SECRET', 'local-demo-secret-change-if-you-want')


def seed():
    """Create the database and the demo accounts. Safe to run every time."""
    import main  # importing main runs init_db(): tables + 120 products + synthetic interactions
    import secrets

    c = main.db()
    now = datetime.now(timezone.utc).isoformat()

    # a local admin so the admin panel can be shown in the demo
    row = c.execute('SELECT id FROM users WHERE email=?', (ADMIN_EMAIL,)).fetchone()
    if row is None:
        salt = secrets.token_hex(16)
        cur = c.execute(
            'INSERT INTO users(name,email,salt,password_hash,role,company,country,created_at) VALUES(?,?,?,?,?,?,?,?)',
            ('Local Admin', ADMIN_EMAIL, salt, main.pw_hash(ADMIN_PASSWORD, salt), 'buyer', 'Sindbad Admin', 'Egypt', now))
        uid = cur.lastrowid
        main.sync_accounts(c)
    else:
        uid = row['id']
    if not c.execute("SELECT 1 FROM user_roles WHERE user_id=? AND role='admin'", (uid,)).fetchone():
        c.execute("INSERT INTO user_roles(user_id,role,granted_at) VALUES(?,?,?)", (uid, 'admin', now))

    # a few events for the demo buyer, so the hybrid recommender has real history to work from
    buyer = c.execute('SELECT id FROM users WHERE email=?', (DEMO_BUYER,)).fetchone()
    if buyer and not c.execute('SELECT 1 FROM interactions WHERE user_id=?', (buyer['id'],)).fetchone():
        picks = [r['id'] for r in c.execute(
            "SELECT id FROM products WHERE category IN ('Packaging','Electronics') ORDER BY id LIMIT 6").fetchall()]
        for pid, event in zip(picks, ['view', 'click', 'cart', 'view', 'click', 'purchase']):
            c.execute('INSERT INTO interactions(user_id,product_id,event_type,created_at) VALUES(?,?,?,?)',
                      (buyer['id'], pid, event, now))

    c.commit()
    products = c.execute('SELECT COUNT(*) n FROM products').fetchone()['n']
    c.close()
    return products


def is_listening(port):
    """True when something is already listening on that local port (a TIME_WAIT socket does not count)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.6)
    try:
        return s.connect_ex(('127.0.0.1', port)) == 0
    finally:
        s.close()


def sindbad_running(port):
    """True when this same project is already answering on that port."""
    import json
    import urllib.request
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/health' % port, timeout=2) as r:
            return json.loads(r.read().decode('utf-8')).get('service') == 'Sindbad'
    except Exception:
        return False


def wait_and_open(port, timeout=150):
    """Open the browser only once the server really answers."""
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/api/health' % port, timeout=2) as r:
                if r.status == 200:
                    time.sleep(0.4)
                    say('')
                    say('  تم. المتصفح بيفتح على: http://127.0.0.1:%d' % port)
                    say('  Done. Opening: http://127.0.0.1:%d' % port)
                    try:
                        webbrowser.open('http://127.0.0.1:%d' % port)
                    except Exception:
                        pass
                    return
        except Exception:
            time.sleep(0.6)
    say('')
    say('  [تنبيه] السيرفر لسه بيقوم. افتح المتصفح بنفسك على: http://127.0.0.1:%d' % port)


def main_run():
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    os.chdir(HERE)
    sys.path.insert(0, HERE)
    say('=' * 64)
    say('   سندباد  |  Sindbad local run')
    say('=' * 64)
    configure()

    if sindbad_running(PORT):
        say('')
        say('  سندباد شغال بالفعل على http://127.0.0.1:%d' % PORT)
        say('  Sindbad is already running here - opening the browser only.')
        try:
            webbrowser.open('http://127.0.0.1:%d' % PORT)
        except Exception:
            pass
        return 0

    say('')
    say('[1/3] تجهيز قاعدة البيانات المحلية (SQLite) ...')
    products = seed()
    say('      قاعدة البيانات جاهزة: %d منتج - ملف sindbad.db جنب الملفات.' % products)
    say('      حساب الأدمن: %s / %s' % (ADMIN_EMAIL, ADMIN_PASSWORD))

    port = PORT
    for candidate in range(PORT, PORT + 10):
        if not is_listening(candidate):
            port = candidate
            break
    else:
        say('[خطأ] كل البورتات من %d ل %d مشغولة. اقفل النوافذ التانية وجرب تاني.' % (PORT, PORT + 9))
        return 1
    if port != PORT:
        say('')
        say('[تنبيه] البورت %d مشغول، هشغل على %d.' % (PORT, port))

    say('')
    say('[2/3] تشغيل السيرفر على http://127.0.0.1:%d' % port)
    say('[3/3] المتصفح هيفتح لوحده أول ما السيرفر يرد (ثواني).')
    say('')
    say('  ***  سيب النافذة دي مفتوحة طول المناقشة - متقفلهاش.  ***')
    say('  ***  للإيقاف: اقفل النافذة، أو اضغط Ctrl+C.  ***')
    say('')

    import uvicorn
    while True:
        threading.Thread(target=wait_and_open, args=(port,), daemon=True).start()
        server = uvicorn.Server(uvicorn.Config('main:app', host='127.0.0.1', port=port, log_level='info'))
        try:
            server.run()
            break
        except KeyboardInterrupt:
            break
        except SystemExit:
            # uvicorn exits when the port cannot be bound: move to the next free one
            port += 1
            if port > PORT + 9:
                say('[خطأ] مفيش بورت فاضي. اقفل النوافذ التانية وجرب تاني.')
                return 1
            say('[تنبيه] مقدرتش أفتح البورت، هجرب %d.' % port)
    say('')
    say('  السيرفر اتوقف. | Server stopped.')
    return 0


if __name__ == '__main__':
    sys.exit(main_run())
