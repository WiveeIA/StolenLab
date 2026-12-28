import os,json,ssl,http.server,threading,functools,sys,time,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess,tempfile
# Run with: python tests/browser_smoke.py web <output_directory>
# Install playwright and its Chromium first, or set CHROMIUM to a known binary.
ROOT=Path(sys.argv[1] if len(sys.argv)>1 else 'web').resolve()
OUT=Path(sys.argv[2] if len(sys.argv)>2 else 'browser-report').resolve(); OUT.mkdir(parents=True,exist_ok=True)
_ephemeral=tempfile.TemporaryDirectory(); _tls=Path(_ephemeral.name)
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-keyout',str(_tls/'key'),'-out',str(_tls/'crt')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT)); tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.load_cert_chain(_tls/'crt',_tls/'key');server.socket=tls.wrap_socket(server.socket,server_side=True);threading.Thread(target=server.serve_forever,daemon=True).start();url='https://127.0.0.1:%s/'%server.server_port
checks=[]; errors=[]; extern=[];perf=[]
def ok(name,flag,details=''):
 checks.append([name,bool(flag),details]);print(('PASS' if flag else 'FAIL'),name,details,flush=True)
def bind(p):
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.on('request',lambda r: extern.append(r.url) if not r.url.startswith((url,'blob:','data:')) else None)
def act(p,a):p.locator(f'[data-act="{a}"]').click(timeout=4000)
def nav(p,v):p.locator(f'[data-page="{v}"]').click()
def state(p):return p.evaluate("JSON.parse(localStorage.getItem('stolenlab.fieldkit.v1'))")
def layouts(p,suffix):
 for v in ['kit','run','log','atlas']:
  nav(p,v)
  result=p.evaluate("""() => {let bad=[...document.querySelectorAll('button')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0&& (e.getBoundingClientRect().width<44||e.getBoundingClientRect().height<44)).map(e=>e.textContent);let over=[...document.querySelectorAll('h1,h2,.stepper,nav button')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent);return [document.documentElement.scrollWidth,innerWidth,bad,over]}""")
  ok(v+' layout '+suffix,result[0]<=result[1]+1 and not result[2] and not result[3],result)
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--ignore-certificate-errors']); print('Browser',br.version)
 for w,h in [(320,640),(360,740),(412,900)]:
  c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=True,ignore_https_errors=True,accept_downloads=True);p=c.new_page();bind(p);p.goto(url,wait_until='networkidle');perf.append(round(p.evaluate("performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd"),1))
  layouts(p,str(w))
  nav(p,'kit');p.evaluate("document.documentElement.style.fontSize='32px'");layouts(p,str(w)+' 200% text');p.evaluate("document.documentElement.style.fontSize=''");nav(p,'kit')
  if w!=412:c.close();continue
  p.screenshot(path=OUT/'inventory-ru.png')
  ok('empty start disabled',p.locator('[data-act=start]').is_disabled())
  act(p,'guide');ok('tutorial opened',p.locator('dialog').evaluate('(d)=>d.open'));act(p,'guideNext');act(p,'guideNext');act(p,'guideNext');ok('tutorial done',state(p)['taught'])
  for id in ['plus0']*2+['plus1']*3:act(p,id)
  ok('stock counts',state(p)['stock']==[2,3,0]);act(p,'plus2');ok('normal size independent',state(p)['stock']==[2,3,1]);act(p,'minus2');p.screenshot(path=OUT/'stock-ru.png')
  act(p,'start');act(p,'next');ok('active consumption',state(p)['active']['stock']==[2,3,0] and state(p)['stock']==[0,0,0]);p.reload();act(p,'resume');ok('reload stage',state(p)['active']['step']==1);act(p,'undo');ok('back step',state(p)['active']['step']==0);act(p,'cancelPrompt');act(p,'close');ok('cancel dismissed',state(p)['active'] is not None);act(p,'cancelPrompt');act(p,'cancel');ok('cancel returns inventory',state(p)['active'] is None and state(p)['stock']==[2,3,0]);act(p,'start');act(p,'next');p.screenshot(path=OUT/'run-ru.png')
  for _ in range(3):act(p,'next')
  ok('finish history once',len(state(p)['history'])==1 and state(p)['active'] is None);p.screenshot(path=OUT/'history-ru.png')
  with p.expect_download() as dl:act(p,'export')
  backup=Path(dl.value.path()).read_bytes();ok('backup JSON matches state',json.loads(backup)==state(p));nav(p,'kit');act(p,'plus1');nav(p,'log')
  def upload(content):
   p.locator('#importfile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':content})
  before=state(p)
  for bad in [b'{}',b'{"schema":999}',b'{',b'x'*65537]:
   upload(bad);p.wait_for_timeout(40);ok('invalid import read-only '+str(len(bad)),state(p)==before and not p.locator('dialog').evaluate('(d)=>d.open'))
  legacy=json.loads(backup); legacy['stock']=legacy['stock'][:2]; legacy['history'][0]['stock']=legacy['history'][0]['stock'][:2]; upload(json.dumps(legacy).encode());p.locator('dialog[open]').wait_for();act(p,'restore');ok('legacy 2-size backup migrates',state(p)==json.loads(backup));nav(p,'kit');act(p,'plus1');nav(p,'log');upload(backup);p.locator('dialog[open]').wait_for();act(p,'close');ok('restore dismissed preserves',state(p)==before)
  p.locator('#importfile').set_input_files([]);upload(backup);p.locator('dialog[open]').wait_for();act(p,'restore');ok('restore after confirmation',state(p)==json.loads(backup))
  p.locator('#lang').click();nav(p,'atlas');ok('English translation',p.locator('html').get_attribute('lang')=='en' and p.locator('h1').text_content()=='Field atlas');act(p,'fx');ok('effects off',not state(p)['fx'] and not p.locator('body').evaluate("(b)=>b.classList.contains('fx')"));p.screenshot(path=OUT/'atlas-en.png');act(p,'fx');c2=c;p.emulate_media(reduced_motion='reduce');ok('OS reduce motion',p.locator('.hero img').evaluate("e=>getComputedStyle(e).animationName")=='none')
  nav(p,'kit');p.locator('[data-act=plus0]').focus();p.keyboard.press('Enter');ok('keyboard increment',state(p)['stock'][0]==1);p.keyboard.press('Tab');ok('focus remains control',p.evaluate("document.activeElement.tagName")=='BUTTON')
  p.evaluate("navigator.serviceWorker.ready");p.wait_for_function("navigator.serviceWorker.controller !== null");c.set_offline(True);p.reload(wait_until='domcontentloaded');ok('offline reload + saved lang',p.locator('html').get_attribute('lang')=='en' and p.locator('h1').text_content()=='Field kit');ok('offline logo loaded',p.locator('header img').evaluate('(e)=>e.complete && e.naturalWidth>0'));nav(p,'log');ok('offline history',len(state(p)['history'])==1);nav(p,'atlas');p.locator('img[src$="qr.svg"]').evaluate("(im)=>im.decode()");ok('offline atlas images',p.locator('main img').evaluate_all("es=>es.length>=2&&es.every(e=>e.complete&&e.naturalWidth>0)"));c.close()
 # A separate synthetic storage-quota failure; it must not claim persistence.
 c=br.new_context(viewport={'width':360,'height':740},ignore_https_errors=True,accept_downloads=True)
 c.add_init_script("Storage.prototype.setItem=function(){throw new DOMException('Synthetic quota fixture','QuotaExceededError');};")
 p=c.new_page();bind(p);p.goto(url);act(p,'plus2');act(p,'start')
 for _ in range(4):act(p,'next')
 ok('failed storage no false success',p.locator('#toast').text_content()!='Партия сохранена' and state(p) is None)
 p.locator('#toast').filter(has_text='Не удалось сохранить').wait_for(state='hidden',timeout=6000)
 ok('persistent storage warning after toast',p.get_by_role('alert').count()==1 and 'памяти' in p.get_by_role('alert').text_content())
 nav(p,'atlas');ok('failure banner persists after navigation',p.get_by_role('alert').count()==1)
 nav(p,'log')
 with p.expect_download() as dl:act(p,'export')
 escaped=json.loads(Path(dl.value.path()).read_bytes());ok('recover unsaved history via export',len(escaped['history'])==1 and escaped['history'][0]['stock']==[0,0,1]);c.close()
 br.close()
ok('no page errors',not errors,errors);ok('no cross-origin requests during scenarios',not extern,extern);print('DCL ms',perf);print('TOTAL',sum(x[1] for x in checks),'/',len(checks));(OUT/'browser-result.json').write_text(json.dumps({'checks':checks,'dcl_ms':perf,'sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in ROOT.iterdir() if f.is_file()}},ensure_ascii=False,indent=2))

server.shutdown(); _ephemeral.cleanup(); sys.exit(0 if all(x[1] for x in checks) else 1)
