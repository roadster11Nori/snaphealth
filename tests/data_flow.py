import json, asyncio, datetime, io, re, os, tempfile
TMP=tempfile.gettempdir()
from PIL import Image
from playwright.async_api import async_playwright
t=datetime.date.today(); D=lambda i:(t-datetime.timedelta(days=i)).isoformat()
buf=io.BytesIO(); Image.effect_noise((500,400),60).convert('RGB').save(buf,'JPEG'); IMG={'name':'a.jpg','mimeType':'image/jpeg','buffer':buf.getvalue()}
U='http://localhost:8775/index.html'
SEED="""(M)=>new Promise(r=>{const q=indexedDB.open('snaphealth',1);q.onsuccess=()=>{const tx=q.result.transaction('meals','readwrite');M.forEach(m=>tx.objectStore('meals').put(m));tx.oncomplete=()=>{q.result.close();r()}}})"""
ALL="""()=>new Promise(r=>{const q=indexedDB.open('snaphealth',1);q.onsuccess=()=>{const tx=q.result.transaction(['meals','photos','kv']);const a=tx.objectStore('meals').getAll(),b=tx.objectStore('photos').getAllKeys(),c=tx.objectStore('kv').get('deleteQueue');tx.oncomplete=()=>{q.result.close();r({m:a.result,p:b.result,q:c.result||[]})}}})"""
def meal(i,day,p=30,f=20,c=100,state='local',remote=None,names=('x',)):
  return dict(id=i,time=day+'T12:00',meal='LUNCH',title=i,createdAt=1,items=[dict(key=n,name=n,g0=100,g=100,n0=dict(kcal=p*4+f*9+c*4,p=p,f=f,c=c,fb=0,sg=0,na=0)) for n in names],sync=dict(state=state,remote=remote or {},split=None,error=''))
health={}; H={'n':0,'delay':0,'bad':set(),'delcalls':[]}
gem={'v':None,'req':[]}
async def new(b,cfg):
  ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,accept_downloads=True); pg=await ctx.new_page(); pg.errs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
  await pg.route('**/accounts.google.com/**',lambda r:r.abort())
  async def g(route):
    B=json.loads(route.request.post_data); gem['req'].append((re.search(r'models/([^:]+)',route.request.url)[1],B))
    if 'tools' in B: o={"candidates":[{"content":{"parts":[{"text":"memo"}]},"groundingMetadata":{"groundingChunks":[{"web":{"uri":"https://e.com/a","title":"e.com"}}]}}]}
    else: o={"candidates":[{"content":{"parts":[{"text":json.dumps(gem['v'])}]}}]}
    await route.fulfill(status=200,content_type='application/json',body=json.dumps(o))
  await pg.route('**/generativelanguage.googleapis.com/**',g)
  async def h(route):
    B=json.loads(route.request.post_data)
    if 'batchDelete' in route.request.url:
      H['delcalls'].append(B['names'])
      if H['bad']&set(B['names']): return await route.fulfill(status=400,body='bad')
      for n in B['names']: health.pop(n,None)
      return await route.fulfill(status=200,content_type='application/json',body='{}')
    H['n']+=1; n='dp/%d'%H['n']; health[n]=B['nutritionLog']['foodDisplayName']; await asyncio.sleep(H['delay'])
    await route.fulfill(status=200,content_type='application/json',body=json.dumps({'name':n}))
  await pg.route('**/health.googleapis.com/**',h)
  await pg.goto(U); await pg.evaluate("c=>localStorage.setItem('sh_cfg',JSON.stringify(c))",cfg); return pg
tab=lambda pg,v: pg.click(f'.tab[data-v={v}]')
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None)
  # --- balance
  pg=await new(b,dict(apikey='k',theme='dark',target=1300))
  await pg.evaluate(SEED,[meal('a',D(0),20,60,40),meal('b',D(1),17,10,60)]); await pg.reload(); await pg.wait_for_timeout(400)
  await tab(pg,'balance'); print('card hidden on balance:',not await pg.is_visible('#sum-card'),'marks',await pg.locator('.over-mark').count())
  await pg.screenshot(path=TMP+'/c.png',full_page=True)
  await pg.click('[data-act=bal-day][data-v="-1"]'); print('yesterday advice:',await pg.inner_text('#bal-advice'),await pg.inner_text('#bal-rows'))
  await tab(pg,'capture'); await pg.click('#sum-card'); print('card opens:',await pg.text_content('#bal-date'))
  # --- web search keeps items / models
  gem['v']=dict(mealTitle='s',items=[dict(name='キャベツ',estimatedGrams=100,kcal=20,proteinG=1,fatG=0,carbsG=4,source='estimate'),dict(name='ドレッシング',estimatedGrams=15,kcal=60,proteinG=0,fatG=6,carbsG=1,source='estimate')])
  await tab(pg,'capture'); await pg.set_input_files('#inp-gal',IMG); await pg.wait_for_selector('#box-result:not(.hidden)')
  gem['v']=dict(mealTitle='s',items=[dict(name='カットキャベツA',prevName='キャベツ',estimatedGrams=100,kcal=22,proteinG=1,fatG=0,carbsG=4,source='web')])
  await pg.click('#btn-web'); await pg.click('[data-act=web-apply]'); print('web items:',await pg.eval_on_selector_all('.name-in','e=>e.map(x=>x.value)'),[r[0] for r in gem['req']])
  await pg.click('#btn-hi'); await pg.wait_for_selector('#box-result:not(.hidden)'); print('hi model:',gem['req'][-1][0]); await pg.click('#btn-save'); await pg.wait_for_selector('.hcard')
  # --- history paging + backup
  await pg.evaluate(SEED,[meal('h%d'%i,D(i+2)) for i in range(70)]); await pg.reload(); await pg.wait_for_timeout(400); await tab(pg,'history')
  n1=await pg.locator('.day').count(); await pg.click('[data-act=hist-more]'); print('history days',n1,'->',await pg.locator('.day').count(),await pg.text_content('[data-act=hist-more]'))
  await tab(pg,'settings')
  async with pg.expect_download() as di: await pg.click('#btn-export')
  await (await di.value).save_as(TMP+'/bk.json'); print('backup',os.path.getsize(TMP+'/bk.json'),await pg.text_content('#toast')); A=await pg.evaluate(ALL); print('errs',pg.errs)
  q=await new(b,dict(apikey='k')); await q.reload(); await tab(q,'settings')
  open(TMP+'/x.json','w').write('hello'); await q.set_input_files('#inp-import',TMP+'/x.json'); await q.wait_for_selector('#toast.err'); print('bad file:',await q.text_content('#toast'))
  for k in range(2):
    await q.set_input_files('#inp-import',TMP+'/bk.json'); await q.wait_for_function("k=>document.getElementById('toast').textContent.includes(k?'すでに':'戻しました')",arg=k); print('import:',await q.text_content('#toast'))
  Z=await q.evaluate(ALL); key=lambda s:sorted((m['id'],m['title'],m['time'],json.dumps([(i['name'],i['g'],i['n0']) for i in m['items']],sort_keys=True,ensure_ascii=False)) for m in s['m'])
  print('identical:',key(A)==key(Z),len(Z['m']),A['p']==Z['p']); await tab(q,'history'); await q.wait_for_timeout(300)
  print('photo renders:',await q.evaluate("[...document.querySelectorAll('img[data-photo]')].every(i=>i.naturalWidth>0)"))
  open(TMP+'/old.json','w').write(json.dumps(dict(app='SnapHealth',version=2,meals=[meal('old',D(3)),dict(meal('<img src=x onerror=alert(1)>',D(3)),meal='zz')]),indent=2)); await tab(q,'settings'); await q.set_input_files('#inp-import',TMP+'/old.json'); await q.wait_for_function("document.getElementById('toast').textContent.startsWith('2件')"); print('old format:',await q.text_content('#toast'),q.errs)
  # --- sync races
  live=dict(apikey='k',mode='live',token='t'); H['delay']=.8
  async def race(name,act):
    health.clear(); s=await new(b,live); await s.evaluate(SEED,[meal('m1',D(0),state='pending'),meal('m2',D(1),state='pending')]); await s.reload(); await tab(s,'history')
    await act(s); await s.wait_for_timeout(5500); Z=await s.evaluate(ALL); print(name,'local',[(m['title'],m['sync']['state']) for m in Z['m']],'health',sorted(health.values()),'queue',Z['q'],await s.text_content('#badge-mode'),s.errs)
  async def ed(s): await s.click('.hcard'); await s.click('[data-act=edit]'); await s.fill('#res-title','EDITED'); await s.click('#btn-save')
  async def de(s): await s.click('.hcard'); await s.click('[data-act=del]')
  await race('edit during send:',ed); await race('delete during send:',de)
  # --- delete queue with one bad
  health.clear(); health.update({'dp/a':'A','dp/c':'C'}); H['bad']={'dp/b'}; H['delay']=0; s=await new(b,live)
  await s.evaluate("""()=>new Promise(r=>{const q=indexedDB.open('snaphealth',1);q.onsuccess=()=>{const tx=q.result.transaction('kv','readwrite');tx.objectStore('kv').put(['dp/a','dp/b','dp/c'],'deleteQueue');tx.oncomplete=()=>{q.result.close();r()}}})""")
  await s.reload(); await s.wait_for_timeout(800); print('bad delete: health',health,'queue',(await s.evaluate(ALL))['q'],await s.text_content('#toast'))
  await b.close()
asyncio.run(main())
