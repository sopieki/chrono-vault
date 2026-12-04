import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'super-secret-cyber-key-change-me')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'admin123')
DB_NAME = 'vault.db'


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS capsules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                unlock_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                force_unlocked INTEGER DEFAULT 0
            )
        ''')
        count = conn.execute('SELECT COUNT(*) FROM capsules').fetchone()[0]
        if count == 0:
            now = datetime.now().strftime('%Y-%m-%d %H:%M')
            demo = [
                ('Neo_99', 'Привет из прошлого', 'Надеюсь, в 2026 году летающие машины уже изобрели!', '2025-01-01', now, 0),
                ('Аноним', 'Секрет успеха', 'Никогда не сдавайся, даже если код не компилируется с 10-го раза.', '2028-12-31', now, 0),
                ('Architect', 'Протокол Омега', 'Эта капсула запечатана до 2030 года. Доступ только для потомков.', '2030-05-15', now, 0)
            ]
            conn.executemany(
                'INSERT INTO capsules (author, title, message, unlock_date, created_at, force_unlocked) VALUES (?, ?, ?, ?, ?, ?)',
                demo
            )


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        author = request.form.get('author', '').strip() or 'Аноним'
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        unlock_date = request.form.get('unlock_date', '').strip()

        if title and message and unlock_date:
            created_at = datetime.now().strftime('%Y-%m-%d %H:%M')
            with get_db() as conn:
                conn.execute(
                    'INSERT INTO capsules (author, title, message, unlock_date, created_at) VALUES (?, ?, ?, ?, ?)',
                    (author, title, message, unlock_date, created_at)
                )
        return redirect(url_for('index'))

    today = datetime.now().strftime('%Y-%m-%d')
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM capsules ORDER BY id DESC').fetchall()

    capsules = []
    for r in rows:
        is_open = (r['unlock_date'] <= today) or (r['force_unlocked'] == 1)
        capsules.append({
            'id': r['id'],
            'author': r['author'],
            'title': r['title'],
            'message': r['message'] if is_open else '████████ [ДАННЫЕ ЗАШИФРОВАНЫ ДО ДАТЫ ОТКРЫТИЯ] ████████',
            'unlock_date': r['unlock_date'],
            'created_at': r['created_at'],
            'is_open': is_open
        })

    return render_template('index.html', capsules=capsules, today=today)


@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST' and 'password' in request.form:
        if request.form['password'] == ADMIN_PASSWORD:
            session['is_admin'] = True
            return redirect(url_for('admin'))
        flash('Неверный ключ доступа!')

    if not session.get('is_admin'):
        return render_template('admin.html', logged_in=False)

    with get_db() as conn:
        capsules = conn.execute('SELECT * FROM capsules ORDER BY id DESC').fetchall()

    today = datetime.now().strftime('%Y-%m-%d')
    stats = {
        'total': len(capsules),
        'locked': sum(1 for c in capsules if c['force_unlocked'] == 0 and c['unlock_date'] > today),
    }
    return render_template('admin.html', logged_in=True, capsules=capsules, stats=stats)


@app.route('/admin/toggle/<int:capsule_id>')
def toggle_lock(capsule_id):
    if not session.get('is_admin'):
        return redirect(url_for('admin'))
    with get_db() as conn:
        curr = conn.execute('SELECT force_unlocked FROM capsules WHERE id = ?', (capsule_id,)).fetchone()
        if curr:
            new_val = 0 if curr['force_unlocked'] == 1 else 1
            conn.execute('UPDATE capsules SET force_unlocked = ? WHERE id = ?', (new_val, capsule_id))
    return redirect(url_for('admin'))


@app.route('/admin/delete/<int:capsule_id>')
def delete_capsule(capsule_id):
    if not session.get('is_admin'):
        return redirect(url_for('admin'))
    with get_db() as conn:
        conn.execute('DELETE FROM capsules WHERE id = ?', (capsule_id,))
    return redirect(url_for('admin'))


@app.route('/admin/logout')
def logout():
    session.pop('is_admin', None)
    return redirect(url_for('index'))


init_db()

if __name__ == '__main__':
    app.run(debug=True)
