from pathlib import Path
import sys,subprocess,hashlib,sysconfig,os
root=Path(__file__).resolve().parent
os.chdir(root)
if sys.version_info[:2]!=(3,15) or sysconfig.get_platform()!='win-amd64' or sysconfig.get_config_var('Py_GIL_DISABLED'):
    sys.exit('Use standard CPython 3.15 for Windows x64 with Tk and pip.')
import tkinter
py=root/'.venv/Scripts/python.exe'
stamp=root/'.venv/installed.txt'
lock=hashlib.sha256(Path('requirements.txt').read_bytes()).hexdigest()
if not py.exists() or not stamp.exists() or stamp.read_text()!=lock:
    print('First use creates a private Python environment and downloads 16 pinned packages from PyPI.')
    if input('See THIRD_PARTY.md. Install dependencies now? [y/N] ').strip().lower()!='y':sys.exit(0)
    subprocess.run([sys.executable,'-I','-m','venv','.venv'],check=True)
    source=['--no-index','--find-links','wheelhouse'] if Path('wheelhouse').is_dir() else ['--index-url','https://pypi.org/simple']
    pip=[py,'-I','-m','pip','--isolated','--disable-pip-version-check']
    subprocess.run(pip+['install','--only-binary=:all:','--require-hashes',*source,'-r','requirements.txt'],check=True)
    subprocess.run(pip+['check'],check=True)
    stamp.write_text(lock)
sys.exit(subprocess.call([py,'-I','-B','get_ogle.py' if '--ogle' in sys.argv else 'start.py',*sys.argv[1:]]))
