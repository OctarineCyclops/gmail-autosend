"""Run the synthetic tests on a disposable copy of allowlisted files."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parents[1]
TESTS = ('tests/test_cli.py', 'tests/test_credentials.py', 'tests/test_html.py',
         'tests/test_sender.py')
SOURCES = tuple(f'src/gmail_autosend/{name}.py' for name in
                ('__init__', 'cli', 'credentials', 'errors', 'html', 'sender'))
FILES = (*SOURCES, *TESTS, 'conftest.py', 'pyproject.toml')
EXPECTED = 29
CHILD = '''
import os, sys

def guard(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname',
                 'socket.sendto', 'webbrowser.open'):
        raise RuntimeError('Blocked offline: ' + event)

sys.addaudithook(guard)
sys.path.insert(0, os.getcwd())
import pytest

class Count:
    collected = 0
    bad = 0
    passed = set()

    def pytest_collection_finish(self, session):
        self.collected = len(session.items)

    def pytest_runtest_logreport(self, report):
        if not report.passed or hasattr(report, 'wasxfail'):
            self.bad += 1
        elif report.when == 'call':
            self.passed.add(report.nodeid)

count = Count()
expected = int(sys.argv[1])
code = pytest.main(['-c', 'pyproject.toml', '--rootdir=.', '-p', 'no:cacheprovider', '-q',
                    *sys.argv[2:]], plugins=[count])
print('expected', expected, 'collected', count.collected, 'passed', len(count.passed))
ok = code == 0 and count.collected == expected and len(count.passed) == expected and not count.bad
sys.exit(0 if ok else 1)
'''


def checked(relative):
    path = ROOT / relative
    for part in [*reversed(path.parents), path]:
        info = os.lstat(part)
        reparse = getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        if stat.S_ISLNK(info.st_mode) or reparse:
            raise SystemExit(f'Refusing link or reparse point: {part}')
    if not stat.S_ISREG(info.st_mode):
        raise SystemExit(f'Not a regular file: {path}')
    return path


def main():
    if sys.argv[1:] == ['--list']:
        print(*FILES, sep=chr(10))
        return 0
    if sys.argv[1:]:
        raise SystemExit('Usage: run_offline_tests.py [--list]')
    sources = [(name, checked(name)) for name in FILES]
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        work, home, scratch = base / 'work', base / 'home', base / 'tmp'
        for folder in (work, home, scratch):
            folder.mkdir()
        for name, source in sources:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'COMSPEC') if k in os.environ}
        env.update(TEMP=str(scratch), TMP=str(scratch), HOME=str(home), USERPROFILE=str(home),
                   APPDATA=str(home), LOCALAPPDATA=str(home), PYTHONDONTWRITEBYTECODE='1',
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
        try:
            result = subprocess.run(
                [sys.executable, '-I', '-B', '-c', CHILD, str(EXPECTED), *TESTS],
                cwd=work, env=env, timeout=120)
        except subprocess.TimeoutExpired:
            print('Timed out', file=sys.stderr)
            return 1
    return 0 if result.returncode == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
