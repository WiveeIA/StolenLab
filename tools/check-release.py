"""Verify the independently signed release archive matches version, identity and web sources."""
import hashlib, os, re, subprocess, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]; apk=Path(sys.argv[1]);tag=sys.argv[2];sdk=Path(os.environ['SDK'])/'android-15'
def require(v,msg):
 if not v:raise SystemExit(msg)
def cmd(*args):return subprocess.check_output([str(x) for x in args],text=True)
doc=ET.parse(root/'AndroidManifest.xml').getroot(); android='{http://schemas.android.com/apk/res/android}'
require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag) and doc.attrib[android+'versionName']==tag[1:],'version mismatch')
cert=cmd(sdk/'apksigner','verify','--verbose','--print-certs',apk)
require(re.search(r'^Signer #1 certificate SHA-256 digest: 7221d37c430f6dcfd16c1b5709dd8ebd7bf2bddc38ffbb28a3a4ba5200efa704$',cert,re.M) and re.search(r'^Number of signers: 1$',cert,re.M),'unexpected certificate')
require('Verified using v2 scheme (APK Signature Scheme v2): true' in cert,'missing v2 signature')
cmd(sdk/'zipalign','-c','4',apk)
badging=cmd(sdk/'aapt2','dump','badging',apk)
require("package: name='ia.wivee.stolenlab.app' versionCode='"+doc.attrib[android+'versionCode']+"' versionName='"+tag[1:]+"'" in badging and 'uses-permission:' not in badging,'identity/version/permission mismatch')
with zipfile.ZipFile(apk) as z:
 require(not z.testzip(),'bad CRC')
 allow={'index.html','model.js','style.css','app.js','logo.svg','sw.js','site.webmanifest'}
 require({p[7:] for p in z.namelist() if p.startswith('assets/')}==allow,'unexpected packaged assets')
 for f in allow:require(z.read('assets/'+f)==(root/'web'/f).read_bytes(),'web source mismatch: '+f)
 require(len(z.namelist())==len(set(z.namelist())) and 'classes.dex' in z.namelist(),'APK structure mismatch')
 # An independent same-package reference must match every ZIP entry byte-for-byte.
 # v2/v3 signatures are outside the ZIP entry directory. Do not ignore arbitrary META-INF.
 require(len(sys.argv)==4,'reference APK required')
 with zipfile.ZipFile(sys.argv[3]) as reference:
  require(not reference.testzip(),'reference CRC')
  require(len(reference.namelist())==len(set(reference.namelist())),'duplicate reference entry')
  require(set(z.namelist())==set(reference.namelist()),'unexpected/missing APK entry')
  for path in reference.namelist():require(z.read(path)==reference.read(path),'independent rebuild mismatch: '+path)
print(hashlib.sha256(apk.read_bytes()).hexdigest()+'  '+apk.name)

