"""Only invoked by setup inside the newly unpacked application."""
from pathlib import Path
import sys,subprocess
root=Path(__file__).resolve().parent
assert Path(sys.prefix).resolve()==(root/'runtime').resolve()
with (root/'install.log').open('x') as log:
    def run(*args):
        subprocess.run([sys.executable,'-I','-B','-m',*args],cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True)
    run('ensurepip','--default-pip')
    src=['--no-index','--find-links','downloads'] if '--offline' in sys.argv else ['--index-url','https://pypi.org/simple']
    pip=['pip','--isolated','--disable-pip-version-check','--no-cache-dir']
    run(*pip,'install','--only-binary=:all:','--require-hashes','--no-compile','--no-warn-script-location',*src,'-r','requirements.txt')
    run(*pip,'check')
