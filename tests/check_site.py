from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote,urlsplit
import hashlib,zipfile,re
root=Path(__file__).resolve().parents[1]
docs=root/'docs'
def check(p,url):
    u=urlsplit(url)
    if u.scheme in ['http','https','mailto'] or not u.path:return
    q=(p.parent/unquote(u.path)).resolve()
    assert q.is_relative_to(root) and q.is_file(),(p,url)
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ['href','src']:check(p,v)
for p in [*docs.glob('*.html'),*root.glob('app/*.html')]:
    Links().feed(p.read_text(encoding='utf8'))
for p in [root/'README.md',root/'CONTRIBUTING.md',*docs.glob('*.md')]:
    for url in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):check(p,url)
for line in (docs/'SHA256.txt').read_text().splitlines():
    digest,name=line.split('  ')
    assert hashlib.sha256((docs/name).read_bytes()).hexdigest()==digest
with zipfile.ZipFile(next(docs.glob('*Public.zip'))) as z:
    assert z.testzip() is None
    for line in z.read('SHA256.txt').decode().splitlines():
        h,n=line.split('  ')
        assert hashlib.sha256(z.read(n)).hexdigest()==h
with zipfile.ZipFile(next(docs.glob('*RC2.zip'))) as z:
    assert len(z.namelist())==43
    for name in z.namelist():assert z.read(name)==(root/'app'/name).read_bytes(),name
print('PASS. Local links, public package checksums and all 43 source files.')
