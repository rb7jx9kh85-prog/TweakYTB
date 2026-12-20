import email.utils
import gzip
import hashlib
from pathlib import Path
import subprocess
import sys
import shutil

repo = Path('repo')
repo.mkdir(exist_ok=True)
if len(sys.argv)>1:
    src = Path(sys.argv[1])
    assert src.name=='youtube-revival313_0.1.0_iphoneos-arm.deb'
    for field,value in [('Package','ch.revival.youtube313'),('Version','0.1.0'),('Architecture','iphoneos-arm')]:
        assert subprocess.check_output(['dpkg-deb','-f',src,field],text=True).strip()==value
    shutil.copyfile(src,repo/src.name)
else:
    assert not list(repo.glob('*.deb')), 'Specify reviewed deb'
data = subprocess.check_output(['dpkg-scanpackages','.','/dev/null'],cwd=repo)
(repo/'Packages').write_bytes(data)
(repo/'Packages.gz').write_bytes(gzip.compress(data,mtime=0))
release = 'Origin: Revival\nLabel: Revival\nSuite: experimental\nArchitectures: iphoneos-arm\nDate: '+email.utils.formatdate(usegmt=True)+'\nSHA256:\n'
for name in ['Packages','Packages.gz']:
    b = (repo/name).read_bytes()
    release += f' {hashlib.sha256(b).hexdigest()} {len(b)} {name}\n'
(repo/'Release').write_text(release)
assert gzip.decompress((repo/'Packages.gz').read_bytes())==data
if len(sys.argv)>1:
    assert hashlib.sha256(src.read_bytes()).hexdigest().encode() in data

files = ['Packages','Packages.gz','Release'] + sorted(f.name for f in repo.glob('*.deb'))
(repo/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256((repo/name).read_bytes()).hexdigest()}  {name}\n' for name in files))
