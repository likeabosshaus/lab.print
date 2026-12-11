# 0.1.3: page plan (overview + one page per design) rendered with a simulated Illustrator document.
import asyncio, json, os, sys
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','..','out'); os.makedirs(OUT,exist_ok=True)
URL='file://'+os.path.abspath(os.path.join(HERE,'..','com.lab.print','index.html'))
TH=json.load(open('/tmp/thumbs.json')) if os.path.exists('/tmp/thumbs.json') else {}
DOC={"name":"menu.ai","saved":True,"path":"/Users/t/menu.ai","dir":"/Users/t","color":"CMYK",
 "artboards":[{"idx":i,"name":"Artboard %d"%(i+1),"w":1200,"h":600,"over":[5,5,5,5]} for i in range(3)],
 "checks":{"spots":[],"fonts":[],"textFrames":0},"thumbs":["/tmp/labprint_thumbs/ab%d.png"%i for i in range(3)]}
MOCK="""window.__w={};const TH=%s;
window.__adobe_cep__={getSystemPath:()=>'file:///x',addEventListener:()=>{},evalScript:(code,cb)=>{let r='ok';
 if(code.indexOf('"getDoc"')>0)r=JSON.stringify(%s);
 else if(code.indexOf('"pickFolder"')>0)r='{"path":"/Users/t/out"}';
  else if(code.indexOf('"thumbs"')>0)r='{"thumbs":[]}';
  else if(code.indexOf('"exportBegin"')>0){window.__payload=JSON.parse(JSON.parse(code.slice(code.indexOf(',')+1,-1)));r=JSON.stringify({ok:true,out:'/Users/t/out/'+window.__payload.folder,parent:'/Users/t/out',links:1,texts:2})}
  else if(code.indexOf('"exportPrep"')>0||code.indexOf('"exportStep"')>0)r='{"ok":true}';
  else if(code.indexOf('"exportEnd"')>0)r=JSON.stringify({ok:true,out:'/Users/t/out/'+(window.__payload||{}).folder,parent:'/Users/t/out',files:['a.pdf'],fonts:['GoogleSans-Regular'],warnings:['ทดสอบคำเตือน']});
 setTimeout(()=>cb(r),5)}};
window.require=m=>({fs:{readFileSync:p=>({toString:()=>TH[p]||''}),writeFileSync:(p,d)=>{window.__w[p]=d},mkdirSync:()=>{},readdirSync:()=>[],statSync:()=>({isDirectory:()=>false})},
 path:{join:(...a)=>a.join('/'),basename:p=>p.split('/').pop(),dirname:p=>p.split('/').slice(0,-1).join('/')},
 os:{platform:()=>'darwin',tmpdir:()=>'/tmp',homedir:()=>'/u',userInfo:()=>({username:'t'})}})[m];""" % (json.dumps(TH),json.dumps(DOC))
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':1100,'height':760},device_scale_factor=2); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script(MOCK); await pg.goto(URL); await pg.wait_for_timeout(700)
        await pg.evaluate("()=>{S.job.name='ร้านข้าวซอย-ป้ายเมนู';S.job.client='บ้านขุนข้าวซอย';S.job.shop='ร้านป้ายเชียงใหม่';S.job.orderer='ตะวัน';S.job.due='2026-12-18';S.designs.forEach((d,i)=>{d.detail='ป้ายเมนูหน้าร้าน';d.material='ไวนิล';d.qty='1 ชิ้น / ต่อแบบ';d.fin=['เจาะตาไก่'];if(i==1)d.note='พับขอบ 4 ด้าน'});saveS();render()}")
        check(await pg.evaluate("sheetPlan().map(p=>p.t).join(',')")=='overview,detail,detail,detail','3 designs → overview + 3 detail pages')
        for k,name in ((0,'overview'),(1,'detail1'),(2,'detail2')):
            await pg.evaluate("k=>{const d=document.createElement('div');d.id='shot';d.style.cssText='position:fixed;left:0;top:0;width:842px;z-index:999;background:#fff';d.innerHTML=sheetSVG(k);document.querySelector('#shot')?.remove();document.body.append(d)}",k)
            await pg.wait_for_timeout(150); await (await pg.query_selector('#shot')).screenshot(path=OUT+'/sheet_%s.png'%name)
        await pg.evaluate("()=>document.querySelector('#shot').remove()")
        await pg.screenshot(path=OUT+'/ui_pages.png')
        check(await pg.evaluate("pageLabel(2)")=='แบบที่ 2 · Artboard 2','page label')
        # sizes of the big drawing vs the old combined layout
        big=await pg.evaluate("()=>{const d=document.createElement('div');d.innerHTML=sheetSVG(1);return +d.querySelector('#art_1').getAttribute('width')}")
        await pg.evaluate("()=>{S.sheetMode='combined';render()}")
        small=await pg.evaluate("()=>{const d=document.createElement('div');d.innerHTML=sheetSVG(0);return +d.querySelector('#art_1').getAttribute('width')}")
        check(big>small*2,'detail drawing %.0f pt wide vs %.0f pt combined'%(big,small))
        check(await pg.evaluate("pageCount()")==1,'combined → 1 page')
        await pg.evaluate("()=>{S.sheetMode='split';S.designs.slice(1).forEach(d=>d.on=false);render()}")
        check(await pg.evaluate("sheetPlan().map(p=>p.t+(p.solo?'-solo':'')).join(',')")=='detail-solo','1 design → one detail page')
        await pg.evaluate("()=>{S.job.note='ขอ proof ก่อนพิมพ์จริง';const d=document.createElement('div');d.id='shot';d.style.cssText='position:fixed;left:0;top:0;width:842px;z-index:999';d.innerHTML=sheetSVG(0);document.body.append(d)}")
        await (await pg.query_selector('#shot')).screenshot(path=OUT+'/sheet_solo.png'); await pg.evaluate("()=>document.querySelector('#shot').remove()")
        await pg.evaluate("()=>{S.designs.forEach(d=>d.on=true);for(let i=0;i<9;i++)S.designs.push(Object.assign(newDesign('ป้ายเล็ก '+(i+1),300,450),{ab:null}));render()}")
        check(await pg.evaluate("sheetPlan().map(p=>p.t[0]).join('')")=='oo'+'d'*12,'12 designs → 2 overview + 12 detail')
        await pg.evaluate("()=>{const d=document.createElement('div');d.id='shot';d.style.cssText='position:fixed;left:0;top:0;width:842px;z-index:999';d.innerHTML=sheetSVG(0);document.body.append(d)}")
        await (await pg.query_selector('#shot')).screenshot(path=OUT+'/sheet_ov8.png'); await pg.evaluate("()=>document.querySelector('#shot').remove()")
        # overflow: nothing drawn outside the page for long text
        await pg.evaluate("()=>{S.designs[0].name='ชื่อแบบที่ยาวมากๆ '.repeat(6);S.designs[0].note='หมายเหตุยาว '.repeat(20);S.designs[0].fin=['ไดคัท','เคลือบด้าน','เจาะตาไก่','ติดโฟม','พับ'];render()}")
        bb=await pg.evaluate("()=>{const d=document.createElement('div');d.style.cssText='position:fixed;left:0;top:0;width:842px';d.innerHTML=sheetSVG(2);document.body.append(d);const sv=d.querySelector('svg').getBoundingClientRect();let bad=0;d.querySelectorAll('#specs text').forEach(t=>{const r=t.getBoundingClientRect();if(r.right>sv.left+330+1||r.bottom>sv.top+581)bad++});d.remove();return bad}")
        check(bb==0,'long texts stay inside the spec block')
        # export → PDF page count
        await pg.evaluate("()=>{S.designs=S.designs.slice(0,3);S.designs[0].name='Artboard 1';S.designs[0].note='';render()}")
        await pg.click('#go')
        for _ in range(100):
            await pg.wait_for_timeout(200)
            if await pg.evaluate("()=>document.querySelector('#mh b')?.textContent==='Export เสร็จแล้ว'"): break
        pdf=[k for k in await pg.evaluate("Object.keys(window.__w)") if k.endswith('.pdf')]
        if pdf:
            import base64; data=base64.b64decode(await pg.evaluate("k=>window.__w[k]",pdf[0])); open(OUT+'/order13.pdf','wb').write(data)
        check(bool(pdf) and data.count(b'/Type /Page ')==4,'exported order PDF has 4 pages')
        check(not errs,'no page errors '+str(errs[:2]))
        await b.close()
asyncio.run(main()); print('\n%d failed'%len(fails)); sys.exit(1 if fails else 0)
