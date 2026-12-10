"""Run a self-contained local demo using the installed MySQL executable."""
import argparse
import csv
import io
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / '.runtime'

def find_mysqld():
    explicit = os.getenv('HOMESTAY_MYSQLD')
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise RuntimeError('HOMESTAY_MYSQLD không trỏ tới mysqld.exe hợp lệ.')
        return path.resolve()
    found = shutil.which('mysqld.exe')
    if found:
        return Path(found).resolve()
    for variable, fallback in [('ProgramFiles', r'C:\Program Files'), ('ProgramW6432', r'C:\Program Files')]:
        folder = Path(os.getenv(variable, fallback)) / 'MySQL'
        candidates = sorted(folder.glob('MySQL Server */bin/mysqld.exe'), reverse=True)
        if candidates:
            return candidates[0].resolve()
    raise RuntimeError('Chưa tìm thấy MySQL Server. Máy nhận cần cài MySQL Server 8.x; '
                       'nếu đã cài ở vị trí khác, đặt HOMESTAY_MYSQLD tới mysqld.exe. '
                       'MySQL Workbench riêng lẻ chưa đủ để chạy database.')


def free_port(preferred):
    with socket.socket() as sock:
        try:
            sock.bind(('127.0.0.1', preferred))
            return preferred
        except OSError:
            sock.bind(('127.0.0.1', 0))
            return sock.getsockname()[1]


def prepare():
    import mysql.connector
    mysqld = find_mysqld()
    RUNTIME.mkdir(exist_ok=True)
    state_path = RUNTIME / 'settings.json'
    if state_path.exists():
        settings = json.loads(state_path.read_text(encoding='utf-8'))
    else:
        settings = dict(db_port=free_port(3307), server_port=free_port(6000),
                        root_password=secrets.token_hex(24), app_password=secrets.token_hex(24))
        state_path.write_text(json.dumps(settings), encoding='utf-8')
    mysql_dir = RUNTIME / 'mysql'
    datadir = mysql_dir / 'data'
    mysql_dir.mkdir(exist_ok=True)
    config = mysql_dir / 'my.ini'
    config.write_text('\n'.join([
        '[mysqld]', 'basedir=' + mysqld.parents[1].as_posix(),
        'datadir=' + datadir.as_posix(), 'port=' + str(settings['db_port']),
        'bind-address=127.0.0.1', 'mysqlx=0', 'character-set-server=utf8mb4',
        'collation-server=utf8mb4_unicode_ci', 'innodb-buffer-pool-size=64M',
        'performance-schema=OFF', 'max-connections=40',
        'log-error=' + (mysql_dir / 'mysql.log').as_posix(),
        'pid-file=' + (mysql_dir / 'mysqld.pid').as_posix(),
    ]) + '\n', encoding='utf-8')
    if not (datadir / 'mysql').exists():
        if datadir.exists() and any(datadir.iterdir()):
            raise RuntimeError('Thư mục MySQL demo chưa khởi tạo đầy đủ; xem .runtime/mysql/mysql.log. Không tự xóa dữ liệu.')
        print('Đang khởi tạo MySQL demo riêng...', flush=True)
        subprocess.run([str(mysqld), '--defaults-file=' + str(config), '--initialize-insecure'],
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    auth = dict(host='127.0.0.1', port=settings['db_port'], user='root',
                password=settings['root_password'], connection_timeout=2)
    def connect():
        return mysql.connector.connect(**auth)
    try:
        admin = connect()
    except mysql.connector.Error:
        with socket.socket() as probe:
            probe.settimeout(1)
            if probe.connect_ex(('127.0.0.1', settings['db_port'])) == 0:
                raise RuntimeError('Cổng MySQL demo đang được tiến trình khác dùng hoặc không khớp cấu hình. Không sửa MySQL hiện có.')
        init = mysql_dir / 'init.sql'
        init.write_text("ALTER USER 'root'@'localhost' IDENTIFIED BY '" + settings['root_password'] + "';\n", encoding='utf-8')
        log = (mysql_dir / 'launcher.log').open('ab')
        process = subprocess.Popen([str(mysqld), '--defaults-file=' + str(config), '--init-file=' + str(init)],
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                   creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
        log.close()
        admin = None
        for _ in range(90):
            if process.poll() is not None:
                raise RuntimeError('MySQL demo không khởi động được; xem .runtime/mysql/mysql.log.')
            try:
                admin = connect()
                break
            except mysql.connector.Error:
                time.sleep(1)
        if admin is None:
            raise RuntimeError('MySQL demo khởi động quá lâu; xem log trước khi chạy lại.')
        init.unlink(missing_ok=True)
    cursor = admin.cursor()
    try:
        schema = (ROOT / 'database/schema.sql').read_text(encoding='utf-8')
        import re
        schema = re.sub(r'--[^\n]*', '', schema)
        for statement in schema.split(';'):
            if statement.strip():
                cursor.execute(statement)
        cursor.execute("CREATE USER IF NOT EXISTS 'homestay_app'@'localhost' IDENTIFIED BY %s", (settings['app_password'],))
        cursor.execute("GRANT ALL PRIVILEGES ON homestay_db.* TO 'homestay_app'@'localhost'")
        admin.commit()
    finally:
        cursor.close()
        admin.close()
    env_path = ROOT / '.env'
    if env_path.exists() and not (RUNTIME / 'env.original').exists():
        (RUNTIME / 'env.original').write_bytes(env_path.read_bytes())
    env_values = dict(DB_HOST='127.0.0.1', DB_PORT=str(settings['db_port']), DB_NAME='homestay_db',
                      DB_USER='homestay_app', DB_PASSWORD=settings['app_password'],
                      SERVER_HOST='127.0.0.1', SERVER_PORT=str(settings['server_port']))
    env_path.write_text(''.join(k + '=' + v + '\n' for k,v in env_values.items()), encoding='utf-8')
    os.environ.update(env_values)
    from server.database.connection import fetch_one, execute
    from server.core.security import hash_password
    from server.seed_demo import DEMO_USERS
    if not fetch_one('SELECT id FROM users LIMIT 1'):
        password = hash_password('123456')
        for name,email,phone,cccd,role in DEMO_USERS:
            execute("""INSERT INTO users(full_name,email,phone,cccd,password_hash,role,status)
                VALUES(%s,%s,%s,%s,%s,%s,'ACTIVE')""", (name,email,phone,cccd,password,role))
    from server.seed_danang_center import seed
    seed()
    verify_installed_catalog()
    print(f'MySQL demo: 127.0.0.1:{settings["db_port"]}; TCP ứng dụng: 127.0.0.1:{settings["server_port"]}', flush=True)
    return settings


def verify_installed_catalog():
    from server.seed_danang_center import load_catalog, PHOTO_DIR
    from server.database.connection import fetch_all
    catalog = load_catalog()
    links = {r['source_key']: r['homestay_id'] for r in fetch_all(
        'SELECT source_key,homestay_id FROM danang_catalog_imports')}
    ready_rooms = ready_photos = 0
    for room in catalog['rooms']:
        hid = links.get(room['source_key'])
        if hid is None:
            continue
        ready_rooms += 1
        for index in range(len(room['images'])):
            path = PHOTO_DIR / f'{hid}.png' if index == 0 else PHOTO_DIR / str(hid) / f'{index+1:02d}.png'
            if path.is_file() and path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'):
                ready_photos += 1
    expected_photos = sum(len(r['images']) for r in catalog['rooms'])
    if ready_rooms != len(catalog['rooms']) or ready_photos != expected_photos:
        raise RuntimeError(f'Dữ liệu chưa đủ: {ready_rooms}/{len(catalog["rooms"])} phòng, '
                           f'{ready_photos}/{expected_photos} ảnh. Chưa mở ứng dụng.')
    print(f'Đã kiểm tra MySQL và thư mục ảnh: {ready_rooms} hạng phòng, {ready_photos} ảnh.', flush=True)


def window_process_running(kind):
    pid_path = RUNTIME / (kind + '.pid')
    if not pid_path.exists():
        return False
    try:
        pid = int(pid_path.read_text(encoding='ascii'))
        result = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                                capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        rows = list(csv.reader(io.StringIO(result.stdout)))
        return any(len(row)>1 and row[1]==str(pid) and row[0].lower() in ('python.exe','pythonw.exe') for row in rows)
    except (OSError, ValueError):
        return False


def server_window():
    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env', override=True)
    from server.views.gui_view import ServerView
    app = ServerView()
    app.after(300, app.start_server)
    app.mainloop()


def client_window():
    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env', override=True)
    from client.views.guided_view import ClientView
    app = ClientView()
    started = time.monotonic()
    def open_catalog():
        if app.busy:
            app.after(150, open_catalog)
            return
        if app.controller.client:
            app.navigate('HOMESTAY_SEARCH')
        elif time.monotonic() - started < 20:
            app.connect()
            app.after(600, open_catalog)
    app.after(1600, open_catalog)
    app.mainloop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--server-window', action='store_true')
    parser.add_argument('--client-window', action='store_true')
    args = parser.parse_args()
    if args.server_window:
        server_window()
        return
    if args.client_window:
        client_window()
        return
    prepare()
    if args.prepare_only:
        return
    for mode in ['--server-window', '--client-window']:
        kind = mode.strip('-')
        if window_process_running(kind):
            print('Cửa sổ đang chạy: ' + kind)
            continue
        log = (RUNTIME / (kind + '.log')).open('ab')
        process = subprocess.Popen([sys.executable, '-X', 'utf8', '-m', 'server.local_demo', mode],
                                   cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                   creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
        (RUNTIME / (kind + '.pid')).write_text(str(process.pid), encoding='ascii')
        log.close()
    print('Đã mở Server và Client. Dùng tài khoản customer@homestay.vn / 123456 khi cần đặt phòng.')


if __name__ == '__main__':
    main()
