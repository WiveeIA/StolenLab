"""Fail closed on unintended public files or suspicious content. Print paths, not matches."""
from pathlib import Path
import re, subprocess, sys
root=Path(__file__).resolve().parents[1]
bad=[]; rels=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().split('\0')
for rel in filter(None,rels):
 p=root/rel
 if p.is_symlink() or not p.is_file(): bad.append(rel); continue
 if any(k in rel.lower() for k in ('.p12','.jks','.keystore','.pem','.pass','.env','/history/','.zip','.apk','.idsig','.gitmodules','.private')) or any(x.startswith('.') and x not in ('.github','.gitignore','.nojekyll') for x in Path(rel).parts): bad.append(rel);continue
 if p.suffix.lower() in {'.png','.jpg','.webp'}: continue
 try: s=p.read_text()
 except (UnicodeError,OSError): bad.append(rel);continue
 if any(re.search(pat,s) for pat in [r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',r'gh[pousr]_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{40,}',r'AKIA[0-9A-Z]{16}',r'AIza[\w-]{35}']):bad.append(rel)
if bad: print('Publish review required for:',*bad,sep='\n'); sys.exit(1)
print('Tracked-file guard passed. This does not establish licensing or replace human review.')

