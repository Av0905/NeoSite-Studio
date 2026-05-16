import json
import os
import sqlite3
import smtplib
from email.message import EmailMessage
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

def load_env(path='.env'):
    if os.path.exists(path):
        with open(path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    os.environ[key] = value

load_env()

DB_PATH = os.getenv('DB_PATH', 'data/harvestiq.db')
SMTP_HOST = os.getenv('SMTP_HOST', '')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASS = os.getenv('SMTP_PASS', '')
FROM_EMAIL = os.getenv('FROM_EMAIL', SMTP_USER)
TO_EMAIL = os.getenv('TO_EMAIL', '')

os.makedirs('data', exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS demo_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            company TEXT,
            message TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def send_email(name, email, company, message):
    if not (SMTP_HOST and FROM_EMAIL and TO_EMAIL):
        return False, 'Email settings missing in .env. Saved to DB only.'

    try:
        msg = EmailMessage()
        msg['Subject'] = f'New Demo Request from {name}'
        msg['From'] = FROM_EMAIL
        msg['To'] = TO_EMAIL
        body = f"""New demo request received:

Name: {name}
Email: {email}
Company: {company or 'N/A'}

Message:
{message}
"""
        msg.set_content(body)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.starttls()
            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True, 'Email sent successfully.'
    except Exception as e:
        print(f"SMTP Error: {e}")
        return False, f"Email failed: {str(e)}"


def serve_static(path):
    file_path = path.lstrip('/') or 'index.html'
    if file_path.startswith('api/'):
        return None
    if not os.path.exists(file_path):
        return None

    content_type = 'text/plain'
    if file_path.endswith('.html'):
        content_type = 'text/html; charset=utf-8'
    elif file_path.endswith('.css'):
        content_type = 'text/css; charset=utf-8'
    elif file_path.endswith('.js'):
        content_type = 'application/javascript; charset=utf-8'

    with open(file_path, 'rb') as f:
        return f.read(), content_type


def app(environ, start_response):
    method = environ['REQUEST_METHOD']
    path = environ.get('PATH_INFO', '/')

    if method == 'POST' and path == '/api/demo':
        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
            body = environ['wsgi.input'].read(length).decode('utf-8')
            data = json.loads(body) if body else {}

            name = data.get('name', '').strip()
            email = data.get('email', '').strip()
            company = data.get('company', '').strip()
            message = data.get('message', '').strip()

            if not (name and email and message):
                raise ValueError('name, email and message are required.')

            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                'INSERT INTO demo_requests (name, email, company, message) VALUES (?, ?, ?, ?)',
                (name, email, company, message),
            )
            conn.commit()
            conn.close()

            email_ok, email_msg = send_email(name, email, company, message)

            response = {
                'ok': True,
                'message': 'Demo request submitted successfully.',
                'emailStatus': email_msg,
                'emailSent': email_ok,
            }
            payload = json.dumps(response).encode('utf-8')
            start_response('200 OK', [('Content-Type', 'application/json'), ('Content-Length', str(len(payload)))])
            return [payload]
        except Exception as e:
            payload = json.dumps({'ok': False, 'message': str(e)}).encode('utf-8')
            start_response('400 Bad Request', [('Content-Type', 'application/json'), ('Content-Length', str(len(payload)))])
            return [payload]

    static = serve_static(path)
    if static:
        body, content_type = static
        start_response('200 OK', [('Content-Type', content_type), ('Content-Length', str(len(body)))])
        return [body]

    payload = b'Not Found'
    start_response('404 Not Found', [('Content-Type', 'text/plain'), ('Content-Length', str(len(payload)))])
    return [payload]


if __name__ == '__main__':
    init_db()
    port = int(os.getenv('PORT', '8000'))
    print(f'Server running at http://localhost:{port}')
    with make_server('', port, app) as server:
        server.serve_forever()
