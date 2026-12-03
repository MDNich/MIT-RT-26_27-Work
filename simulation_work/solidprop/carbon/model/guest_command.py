"""Run an explicit PowerShell command in the existing ANSYS VM.

Reads the command from stdin. A timeout is an uncertain outcome, never permission
to repeat a solver launch. No simulation is started by importing this module.
"""
import argparse
import base64
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--current-user', action='store_true')
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args()
    command = "$ProgressPreference='SilentlyContinue';\n" + sys.stdin.read()
    cmd = ['prlctl', 'exec', 'Windows 11 (1)']
    if args.current_user:
        cmd.append('--current-user')
    # Process-local policy for the user's study scripts; no system policy edit.
    cmd += ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-EncodedCommand',
            base64.b64encode(command.encode('utf-16le')).decode('ascii')]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=args.timeout)
    except subprocess.TimeoutExpired as exc:
        print('Guest command timed out; reconcile its process and files before retrying.', file=sys.stderr)
        for content in (exc.stdout, exc.stderr):
            if content:
                print(content.decode('utf-8', errors='replace'), file=sys.stderr)
        raise SystemExit(124)
    sys.stdout.write(result.stdout.decode('utf-8', errors='replace'))
    sys.stderr.write(result.stderr.decode('utf-8', errors='replace'))
    raise SystemExit(result.returncode)

if __name__ == '__main__':
    main()
