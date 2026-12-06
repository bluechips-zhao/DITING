"""Read-only deployment diagnostics. Never prints config, secrets or command stderr."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys


def command_ok(argv, timeout=15):
    try:
        return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=timeout, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def formatted_output(argv):
    try:
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=15, check=False)
        return result.stdout.decode('utf-8').strip() if result.returncode == 0 else ''
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return ''


def diagnose(mode, binary=None, compose_file=None, env_file=None, image=None, database_host=None, database_port=5432):
    checks = []

    def add(code, status, message, hint=''):
        checks.append({'code': code, 'status': status, 'message': message, 'hint': hint})

    if mode == 'native':
        if binary:
            valid = binary.is_file() and (os.name == 'nt' or os.access(binary, os.X_OK))
            add('application', 'pass' if valid else 'fail', 'Application executable availability',
                '' if valid else 'Extract the matching platform package and preserve executable permission.')
        else:
            add('application', 'skip', 'Application path not provided', 'Use --binary to check the executable.')
        for name in ['node', 'python', 'rg', 'git', 'curl', 'nmap']:
            available = bool(shutil.which(name) or (name == 'python' and shutil.which('python3')))
            add('tool_' + name, 'pass' if available else 'optional_missing', 'Tool availability: ' + name,
                '' if available else 'Install only if needed by your selected tools; core login and configuration can still work.')
    else:
        cli = shutil.which('docker')
        add('docker_cli', 'pass' if cli else 'fail', 'Docker CLI availability',
            '' if cli else 'Install Docker Engine with Compose, or Docker Desktop.')
        if cli:
            engine_kind = formatted_output([cli, 'info', '--format', '{{.OSType}}/{{.Architecture}}'])
            engine = bool(engine_kind)
            add('docker_engine', 'pass' if engine else 'fail', 'Docker engine responds',
                '' if engine else 'Start Docker; on Windows check Docker Desktop status and its diagnostics. Preserve data before any reset.')
            if engine:
                add('linux_engine', 'pass' if engine_kind.startswith('linux/') else 'fail', 'Linux container engine selected',
                    '' if engine_kind.startswith('linux/') else 'Switch Docker Desktop to Linux containers for this deployment.')
            compose = command_ok([cli, 'compose', 'version'])
            add('compose', 'pass' if compose else 'fail', 'Docker Compose availability',
                '' if compose else 'Install the Docker Compose plugin.')
            if compose_file:
                args = [cli, 'compose', '-f', str(compose_file)]
                if env_file:
                    args += ['--env-file', str(env_file)]
                valid = compose_file.is_file() and (not env_file or env_file.is_file()) and command_ok(args + ['config', '--quiet'])
                add('compose_config', 'pass' if valid else 'fail', 'Compose configuration validates',
                    '' if valid else 'Check the selected Compose/env files and required PostgreSQL password locally; config contents are intentionally omitted.')
            if image:
                image_kind = formatted_output([cli, 'image', 'inspect', '--format', '{{.Os}}/{{.Architecture}}', image]) if engine else ''
                valid_image = image_kind == 'linux/amd64'
                add('application_image', 'pass' if valid_image else 'fail', 'Selected local image matches Linux amd64 deployment',
                    '' if valid_image else 'Load the matching reviewed Linux amd64 image archive or build it first. This tool never pulls images.')
    if database_host:
        try:
            with socket.create_connection((database_host, database_port), timeout=3):
                reachable = True
        except OSError:
            reachable = False
        add('database_tcp', 'pass' if reachable else 'fail', 'Explicit database TCP endpoint reachability',
            'TCP reachability does not verify PostgreSQL authentication or schema; use the application setup page for those checks.')
    return {'schema': 1, 'mode': mode, 'os': platform.system(), 'arch': platform.machine(),
            'checks': checks, 'passed': not any(item['status'] == 'fail' for item in checks),
            'configuration_values_in_report': False, 'runtime_data_modified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['native', 'docker'], required=True)
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--compose-file', type=Path)
    parser.add_argument('--env-file', type=Path)
    parser.add_argument('--image')
    parser.add_argument('--database-host')
    parser.add_argument('--database-port', type=int, default=5432)
    args = parser.parse_args()
    if not 1 <= args.database_port <= 65535:
        parser.error('Invalid database port')
    if args.env_file and not args.compose_file:
        parser.error('--env-file requires --compose-file')
    if args.mode == 'native' and (args.compose_file or args.env_file or args.image):
        parser.error('Compose options require --mode docker')
    if args.mode == 'docker' and args.binary:
        parser.error('--binary requires --mode native')
    result = diagnose(**vars(args))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
