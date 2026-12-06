"""Unpack one package and verify it against a disposable local PostgreSQL cluster.

Uses explicit PostgreSQL executables; never starts/stops an installed service.
Only sanitized runtime evidence is retained. The input package is not modified.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import tempfile
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', required=True, type=Path)
    parser.add_argument('--pg-bin', required=True, type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--failure-dir', type=Path, help='Optional new private directory for failed-check logs; never include it in releases')
    args = parser.parse_args()
    if args.receipt.exists():
        parser.error('Receipt already exists')
    if args.failure_dir and args.failure_dir.exists():
        parser.error('Failure directory already exists; preserve prior logs')
    tools = {name: args.pg_bin / (name + ('.exe' if os.name == 'nt' else ''))
             for name in ['initdb', 'pg_ctl', 'createdb']}
    if not all(path.is_file() for path in tools.values()):
        parser.error('Explicit PostgreSQL bin directory must provide initdb, pg_ctl and createdb')
    scripts = Path(__file__).resolve().parent
    subprocess.run([sys.executable, '-B', str(scripts / 'check-package.py'), str(args.package)], check=True)
    with tempfile.TemporaryDirectory(prefix='diting-native-ci-') as directory:
        root = Path(directory)
        with zipfile.ZipFile(args.package) as archive:
            archive.extractall(root / 'package')  # Paths/links validated before extraction.
        executables = list((root / 'package').glob('*/artex.exe' if os.name == 'nt' else '*/artex'))
        if len(executables) != 1:
            raise SystemExit('Package must contain one native binary')
        binary = executables[0]
        binary.chmod(binary.stat().st_mode | 0o100)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        data = root / 'pg-data'
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PG', 'ARTEX_', 'OPENAI_', 'ANTHROPIC_', 'DEEPSEEK_', 'GEMINI_', 'AZURE_OPENAI_', 'OPENROUTER_', 'MISTRAL_'))
               and k.upper() not in {'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY', 'GOOGLE_API_KEY', 'DITING_BACKUP_PASSPHRASE'}}
        env['NO_PROXY'] = '127.0.0.1,localhost'
        log = (root / 'checks.log').open('wb')
        started = False
        stage = 'initialization'
        try:
            def run(argv):
                subprocess.run([str(value) for value in argv], env=env, check=True,
                               stdout=log, stderr=subprocess.STDOUT, timeout=180)
            stage = 'initdb'
            run([tools['initdb'], '-D', data, '-U', 'diting_ci', '-A', 'trust', '--encoding=UTF8', '--no-locale'])
            started = True
            stage = 'database start'
            run([tools['pg_ctl'], '-D', data, '-l', root / 'postgres.log', '-o', f'-h 127.0.0.1 -p {port}', '-w', 'start'])
            for name in ['diting_fresh_ci', 'diting_setup_ci']:
                stage = 'isolated database creation'
                run([tools['createdb'], '-h', '127.0.0.1', '-p', port, '-U', 'diting_ci', name])
            env.update(DITING_FRESH_PG_DSN=f'postgres://diting_ci@127.0.0.1:{port}/diting_fresh_ci?sslmode=disable',
                       DITING_SETUP_PG_DSN=f'postgres://diting_ci@127.0.0.1:{port}/diting_setup_ci?sslmode=disable')
            temporary_receipt = root / 'receipt.json'
            stage = 'application acceptance'
            run([sys.executable, '-B', scripts / 'runtime-acceptance.py', binary, args.version, '--receipt', temporary_receipt])
            receipt = json.loads(temporary_receipt.read_text(encoding='utf-8'))
            receipt['postgres_version'] = subprocess.check_output([str(tools['pg_ctl']), '--version'], env=env).decode('utf-8').strip()
            receipt['package_sha256'] = hashlib.sha256(args.package.read_bytes()).hexdigest()
        except subprocess.SubprocessError:
            if args.failure_dir:
                log.flush()
                args.failure_dir.mkdir(parents=True)
                for name in ['checks.log', 'postgres.log']:
                    if (root / name).is_file():
                        shutil.copy2(root / name, args.failure_dir / name)
            raise SystemExit(f'Isolated native acceptance failed at {stage}; no successful receipt saved')
        finally:
            if started and (data / 'postmaster.pid').is_file():
                # Stop only the cluster created in this temporary directory.
                subprocess.run([str(tools['pg_ctl']), '-D', str(data), '-m', 'fast', '-w', 'stop'],
                               env=env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=60)
            log.close()
        with args.receipt.open('x', encoding='utf-8') as stream:
            json.dump(receipt, stream, indent=2)
            stream.write('\n')
    print('Native package acceptance passed; isolated cluster stopped')


if __name__ == '__main__':
    main()
