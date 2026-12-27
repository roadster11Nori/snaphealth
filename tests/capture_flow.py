import json, asyncio, datetime, io, re, os, tempfile
TMP=tempfile.gettempdir()
from PIL import Image
from playwright.async_api import async_playwright
def it(n,g,k,src='estimate',**x): return dict(name=n,estimatedGrams=g,kcal=k,proteinG=3,fatG=3,carbsG=10,source=src,**x)
buf=io.BytesIO(); Image.new('RGB',(400,300),'#b97').save(buf,'JPEG'); IMG={'name':'a.jpg','mimeType':'image/jpeg','buffer':buf.getvalue()}
reqs=[]; reply={'v':None}; 
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None)
    pg=await (await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2)).new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/accounts.google.com/**',lambda r:r.abort())
    async def gem(route):
      B=json.loads(route.request.post_data); P=B['contents'][0]['parts']
      reqs.append((P[0]['text'],len(P)-1,'tools' in B))
      if reply['v']=='ERR': return await route.fulfill(status=500,body='{}')
      if 'tools' in B: o={"candidates":[{"content":{"parts":[{"text":"クラムチャウダー 1食 150kcal"}]},"groundingMetadata":{"groundingChunks":[{"web":{"uri":"https://example.com/a","title":"example.com"}}]}}]}
      else: o={"candidates":[{"content":{"parts":[{"text":json.dumps(reply['v'])}]}}]}
      await route.fulfill(status=200,content_type='application/json',body=json.dumps(o))
    await pg.route('**/generativelanguage.googleapis.com/**',gem)
    await pg.goto('http://localhost:8775/index.html')
    await pg.evaluate("localStorage.setItem('sh_cfg',JSON.stringify({apikey:'k',theme:'dark',auto:true}))"); await pg.reload(); await pg.wait_for_timeout(400)
    res=lambda: pg.wait_for_selector('#box-result:not(.hidden)')
    names=lambda: pg.eval_on_selector_all('.name-in','e=>e.map(x=>x.value)')
    await pg.click('#btn-text'); await pg.screenshot(path=TMP+'/a.png',full_page=True)
    await pg.click('#btn-text-go'); print('empty:',await pg.text_content('#toast'),len(reqs))
    T='チャーハン半分、<b>クラムチャウダー</b>'; await pg.fill('#inp-text',T)
    reply['v']='ERR'; await pg.click('#btn-text-go'); await pg.wait_for_selector('#toast.err'); await pg.wait_for_selector('#box-idle:not(.hidden)')
    print('error keeps text:',await pg.input_value('#inp-text')==T)
    two=[it('チャーハン',125,250,'label'),it('クラムチャウダー',200,133)]
    reply['v']={"mealTitle":"昼","confidenceScore":70,"healthTip":"x","items":two}; await pg.click('#btn-text-go'); await res()
    print('text req images',reqs[-1][1],T in reqs[-1][0],'画像を解析' in reqs[-1][0],'| not autosaved',await pg.text_content('#hist-count'),'| pills',await pg.eval_on_selector_all('#res-items .pill','e=>e.map(x=>x.textContent)'))
    await pg.wait_for_timeout(300); await pg.screenshot(path=TMP+'/b.png',full_page=True)
    await pg.click('#btn-reset'); print('reset keeps:',await pg.input_value('#inp-text')==T); await pg.click('#btn-text-go'); await res()
    await pg.fill('#res-correction','大盛り'); await pg.click('#btn-recalc'); await res(); await pg.wait_for_timeout(200)
    print('recalc:', '大盛り' in reqs[-1][0] and T in reqs[-1][0] and '前回の解析結果' in reqs[-1][0])
    reply['v']={"mealTitle":"昼","items":[two[0],it('クラムチャウダー',200,150,'web',labelNote='1食')]}
    await pg.click('#btn-web'); await pg.wait_for_selector('[data-act=web-apply]'); print('web req:',[ (r[1],r[2],T in r[0]) for r in reqs[-2:]]); await pg.click('[data-act=web-apply]')
    reply['v']={"mealTitle":"昼","items":[it('チャーハン冷食',125,260,'label',prevName='チャーハン')]}
    await pg.set_input_files('#inp-label',IMG); await pg.wait_for_function("document.querySelector('.name-in')?.value=='チャーハン冷食'"); await res()
    print('label: images',reqs[-1][1],await names())
    await pg.click('#btn-save'); await pg.wait_for_selector('.hcard'); print('saved',await pg.text_content('#hist-count'),'cleared',repr(await pg.input_value('#inp-text')),'icon',await pg.locator('.hcard .ph').count())
    await pg.click('.hcard'); print('detail text shown:',T in await pg.inner_text('#modal-body')); await pg.click('#modal [data-act=edit]'); await res()
    print('edit can recalc:',await pg.is_enabled('#btn-recalc'),await pg.text_content('#res-text')); await pg.click('#btn-reset')
    reply['v']={"mealTitle":"写真","items":two}; await pg.evaluate("document.getElementById('chk-autosend').click()")
    await pg.set_input_files('#inp-gal',IMG); await res(); print('photo: images',reqs[-1][1],'画像を解析' in reqs[-1][0],await pg.is_visible('#res-img'),await pg.is_visible('#res-text'),await pg.text_content('#btn-reset'))
    print('errors',errs); await b.close()
asyncio.run(main())
