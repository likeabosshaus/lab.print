# 0.1.4: step-by-step export with a progress overlay (simulated Illustrator with slow steps).
import asyncio, json, os, sys, base64
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','..','out'); os.makedirs(OUT,exist_ok=True)
URL='file://'+os.path.abspath(os.path.join(HERE,'..','com.lab.print','index.html'))
DOC={"name":"menu.ai","saved":True,"path":"/Users/t/menu.ai","dir":"/Users/t","color":"RGB",
 "artboards":[{"idx":i,"name":"Artboard %d"%(i+1),"w":1200,"h":600,"over":None} for i in range(3)],"checks":{"spots":[],"fonts":[],"textFrames":2}}
MOCK="""window.__log=[];window.__w={};window.__fail=null;
const DOC=%s,SLOW={exportStep:220,thumbs:120,exportBegin:200,exportPrep:120};
window.__adobe_cep__={getSystemPath:()=>'file:///x',addEventListener:()=>{},evalScript:(code,cb)=>{const m=code.match(/LABPRINT\\.run\\("(\\w+)"/),n=m?m[1]:'';window.__log.push(n);
  let r='ok';const arg=()=>JSON.parse(JSON.parse(code.slice(code.indexOf(',')+1,-1)));
  if(n==='getDoc')r=JSON.stringify(DOC);else if(n==='pickFolder')r='{"path":"/Users/t/out"}';
  else if(n==='thumbs')r=JSON.stringify({thumbs:[]});
  else if(n==='exportBegin'){window.__payload=arg();r=JSON.stringify({ok:true,out:'/Users/t/out/'+window.__payload.folder,parent:'/Users/t/out',links:2,texts:5})}
  else if(n==='exportPrep')r='{"ok":true}';
  else if(n==='exportStep'){const a=arg();window.__steps=(window.__steps||[]).concat([a.i+':'+a.fmt]);r=window.__fail&&window.__steps.length===window.__fail?'{"error":"บันทึกไม่สำเร็จ (ทดสอบ)"}':'{"ok":true}'}
  else if(n==='exportEnd')r=JSON.stringify({ok:true,out:'/Users/t/out/'+(window.__payload||{}).folder,parent:'/Users/t/out',files:[],fonts:['GoogleSans-Regular'],warnings:['ทดสอบคำเตือน']});
  else if(n==='openFolder')r='{"ok":true}';
  setTimeout(()=>cb(r),SLOW[n]||5)}};
window.require=m=>({fs:{readFileSync:()=>({toString:()=>''}),writeFileSync:(p,d)=>{window.__w[p]=d},mkdirSync:()=>{},readdirSync:d=>d.endsWith('preview')?['01.jpg']:['00_ใบสั่งพิมพ์.pdf','01_a.pdf','preview'],statSync:p=>({isDirectory:()=>p.endsWith('preview'),size:1}),openSync:()=>1,writeSync:()=>{},closeSync:()=>{}},
 path:{join:(...a)=>a.join('/'),basename:p=>p.split('/').pop(),dirname:p=>p.split('/').slice(0,-1).join('/')},
 os:{platform:()=>'darwin',tmpdir:()=>'/tmp',homedir:()=>'/u',userInfo:()=>({username:'t'})}})[m];""" % json.dumps(DOC)
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
async def page(b):
    pg=await b.new_page(viewport={'width':400,'height':760}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.add_init_script(MOCK); await pg.goto(URL); await pg.wait_for_timeout(600); return pg,errs
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'])
        # full run
        pg,errs=await page(b)
        await pg.evaluate("()=>{S.fmt={pdf:true,ai:true,jpg:true,eps:false,svg:false,tiff:false,zip:true};S.opt.font='embed';saveS();render()}")
        await pg.click('#go'); seen=[]; pcts=[]
        for _ in range(400):
            await pg.wait_for_timeout(30)
            st=await pg.evaluate("()=>{const t=document.querySelector('#mb h2');const p=document.querySelector('.pmeta b');return [t?t.textContent:'',p?p.textContent:'',document.querySelector('#mh b')?.textContent]}")
            if st[0] and st[0] not in seen: seen.append(st[0])
            if st[1]: pcts.append(int(st[1].rstrip('%') or 0))
            if st[2]=='Export เสร็จแล้ว': break
            if len(seen)==6: await pg.screenshot(path=OUT+'/progress_400.png')
        print('   steps shown:',' | '.join(seen))
        check(any('ภาพ artboard 1 / 3' in s for s in seen) and any('แบบที่ 2 / 3 · บันทึก PDF' in s for s in seen) and any('ใบสั่งพิมพ์ หน้า 1 / 4' in s for s in seen),'progress says what it is doing (thumbs → files → sheet)')
        check(pcts==sorted(pcts) and pcts[-1]>=90,'bar only moves forward (%s … %s%%)'%(pcts[:3],pcts[-1] if pcts else None))
        log=await pg.evaluate("window.__log.filter(n=>n&&n!=='getDoc')")
        print('   host calls:',log)
        check(log[:5]==['pickFolder','thumbs','thumbs','thumbs','exportBegin'] and log.count('exportStep')==9 and log.count('exportEnd')==1,'host calls: folder, 3 thumbs, begin, 9 steps, 1 end')
        check(await pg.inner_text('#mh b')=='Export เสร็จแล้ว' and 'ทดสอบคำเตือน' in await pg.inner_text('#mb'),'result panel with warnings')
        w=await pg.evaluate("Object.keys(window.__w)"); check(any(k.endswith('00_ใบสั่งพิมพ์.pdf') for k in w),'order sheet PDF written')
        await pg.screenshot(path=OUT+'/export_done.png')
        check(not errs,'no page errors '+str(errs[:2]))
        # stop in the middle
        pg,errs=await page(b)
        await pg.click('#go'); 
        for _ in range(60):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("(window.__steps||[]).length>=2"): break
        await pg.click('#mh button:has-text("หยุด")'); await pg.wait_for_timeout(900)
        log=await pg.evaluate("window.__log")
        check(await pg.inner_text('#mh b')=='หยุด export แล้ว' and log.count('exportEnd')==1 and log.count('exportStep')<9,'stop: ends after the current step, temp copy closed once (%d steps)'%log.count('exportStep'))
        # host error mid-way → cleanup
        pg,errs=await page(b)
        await pg.evaluate("()=>{window.__fail=3}"); await pg.click('#go'); await pg.wait_for_timeout(4000)
        log=await pg.evaluate("window.__log")
        check('บันทึกไม่สำเร็จ' in await pg.inner_text('#mb') and log.count('exportEnd')==1,'host error → message + temp copy closed')
        # Escape does nothing while exporting
        pg,errs=await page(b)
        await pg.click('#go'); await pg.wait_for_timeout(500); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
        check(await pg.evaluate("ov.classList.contains('open')"),'Esc does not hide the progress')
        await b.close()
asyncio.run(main()); print('\n%d failed'%len(fails)); sys.exit(1 if fails else 0)
