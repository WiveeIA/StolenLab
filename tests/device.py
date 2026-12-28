"""Check a TEST variant on already-booted emulator using rendered accessibility nodes."""
import re, subprocess, time, sys
from pathlib import Path
from xml.etree import ElementTree as ET
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
pkg='ia.wivee.stolenlab.trial'
def adb(*args,timeout=60):return subprocess.check_output(['adb',*map(str,args)],timeout=timeout)
def open_app():adb('shell','am','start','-W','-n',pkg+'/ia.wivee.stolenlab.Lab')
def nodes():
 adb('shell','uiautomator','dump','/sdcard/fieldkit-smoke.xml',timeout=15)
 return list(ET.fromstring(adb('exec-out','cat','/sdcard/fieldkit-smoke.xml')).iter('node'))
def label(n):return (n.get('content-desc','')+' '+n.get('text','')).strip()
def seek(word,limit=25):
 end=time.monotonic()+limit; tries=0
 while time.monotonic()<end:
  try:
   for n in nodes():
    if word in label(n):
     a=list(map(int,re.findall(r'\d+',n.get('bounds',''))))
     if len(a)==4 and a[2]>a[0] and a[3]>a[1]:return n
  except (subprocess.CalledProcessError,subprocess.TimeoutExpired,ET.ParseError):pass
  tries+=1
  if tries in (2,4,6):
   res=adb('shell','wm','size').decode()
   matches=re.findall(r'(?:Physical|Override) size: (\d+)x(\d+)',res)
   if matches:
    w,h=map(int,matches[-1]); down=(tries==6)
    adb('shell','input','swipe',w//2,h*(35 if down else 73)//100,w//2,h*(73 if down else 35)//100,370)
  time.sleep(0.7)
 raise RuntimeError('missing visible control: '+word)
def tap(word):
 n=seek(word); a=list(map(int,re.findall(r'\d+',n.get('bounds',''))))
 if len(a)!=4:raise RuntimeError('missing tap bounds')
 adb('shell','input','tap',(a[0]+a[2])//2,(a[1]+a[3])//2);time.sleep(.4)
def check_code(want):
 info=adb('shell','dumpsys','package',pkg).decode()
 if not re.search(r'\bversionCode='+str(want)+r'\b',info):raise RuntimeError('wrong installed version')
adb('install','-r','dist/StolenLab-Baseline.apk');check_code(9999);open_app();seek('Полевой набор');tap('Добавить: Маленький');tap('Начать партию');seek('Проверь инвентарь')
adb('shell','am','force-stop',pkg);open_app();tap('Продолжить партию');seek('Проверь инвентарь')
adb('install','-r','dist/StolenLab-Trial.apk');check_code(10000);adb('shell','am','force-stop',pkg);open_app();tap('Продолжить партию');seek('Проверь инвентарь')
png=adb('exec-out','screencap','-p')
if not png.startswith(b'\x89PNG\r\n\x1a\n') or len(png)<1000:raise RuntimeError('invalid emulator screenshot')
(out/'device-run.png').write_bytes(png)
print('PASS: installed synthetic baseline, opened WebView, updated stock, started run, restored after force-stop, upgraded same-signer trial, restored active run, captured actual emulator frame.')

