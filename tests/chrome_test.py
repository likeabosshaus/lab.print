import asyncio,base64,json,subprocess
from playwright.async_api import async_playwright
URL='file:///home/claude/labprint/repo/com.lab.print/index.html'
PNG='iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg=='
DOCJ={"name":"Inderma.ai","saved":True,"path":"/Users/t/Inderma.ai","dir":"/Users/t","color":"RGB",
 "artboards":[{"idx":0,"name":"ป้ายช่องทางชำระเงิน","w":600,"h":600,"over":[5,5,2,5]},{"idx":1,"name":"โปสเตอร์เมนูใหม่","w":600,"h":900,"over":[-10,-10,-10,-10]},{"idx":2,"name":"Banner","w":3000,"h":1000,"over":None}],
 "checks":{"rasters":3,"rgbImages":2,"lowRes":1,"minPpi":96,"links":4,"missingLinks":0,"spots":["PANTONE 485 C"],"fonts":["GoogleSans-Regular","Prompt-Medium"],"textFrames":12},
 "thumbs":["/tmp/t/ab0.png","/tmp/t/ab1.png","/tmp/t/ab2.png"]}
MOCK="""
window.__calls=[];window.__writes={};
window.__adobe_cep__={getSystemPath:()=>'file:///Users/t/Library/Application%20Support/Adobe/CEP/extensions/com.lab.print',addEventListener:()=>{},
 evalScript:(code,cb)=>{window.__calls.push(code.slice(0,60));let r='ok';
  if(code.indexOf('"getDoc"')>0)r=JSON.stringify(DOCJ);
  else if(code.indexOf('"pickFolder"')>0)r='{"path":"/Users/t/out"}';
  else if(code.indexOf('"thumbs"')>0)r='{"thumbs":[]}';
  else if(code.indexOf('"exportBegin"')>0){window.__payload=JSON.parse(JSON.parse(code.slice(code.indexOf(',')+1,-1)));r=JSON.stringify({ok:true,out:'/Users/t/out/'+window.__payload.folder,parent:'/Users/t/out',links:1,texts:2})}
  else if(code.indexOf('"exportPrep"')>0||code.indexOf('"exportStep"')>0)r='{"ok":true}';
  else if(code.indexOf('"exportEnd"')>0)r=JSON.stringify({ok:true,out:'/Users/t/out/'+(window.__payload||{}).folder,parent:'/Users/t/out',files:['a.pdf'],fonts:['GoogleSans-Regular'],warnings:['ทดสอบคำเตือน']});
  else if(code.indexOf('"openFolder"')>0)r='{"ok":true}';
  setTimeout(()=>cb(r),10)}};
const B=s=>({toString:()=>s,length:10});
window.require=m=>({fs:{readFileSync:(p)=>p.endsWith('.png')?B(PNG):B(''),writeFileSync:(p,d,e)=>{window.__writes[p]=(d.length||0)+':'+e;if(p.endsWith('.pdf'))window.__pdf=d},readdirSync:(d)=>d.indexOf('out')>0&&!d.endsWith('preview')&&!d.endsWith('Fonts')?['00_ใบสั่งพิมพ์.pdf','01_x.pdf','preview']:[],statSync:(p)=>({isDirectory:()=>p.endsWith('preview'),size:10}),mkdirSync:()=>{},renameSync:()=>{},openSync:()=>1,writeSync:()=>{},closeSync:()=>{}},
 path:{join:(...a)=>a.join('/'),basename:p=>p.split('/').pop(),dirname:p=>p.split('/').slice(0,-1).join('/')},
 os:{platform:()=>'darwin',tmpdir:()=>'/tmp',homedir:()=>'/Users/t'},buffer:{Buffer:{from:()=>[],alloc:()=>({})}}})[m];
""".replace('DOCJ',json.dumps(DOCJ)).replace('PNG',"'"+PNG+"'")
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        errs=[]
        def hook(pg):
            pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:m.type=='error' and 'ERR_' not in m.text and errs.append(m.text))
        # A. plain browser, all sizes
        for w,hh in ((280,420),(340,600),(400,760),(1100,720)):
            pg=await b.new_page(viewport={'width':w,'height':hh});hook(pg);await pg.goto(URL);await pg.wait_for_timeout(300)
            for t in ('job','designs','files','bleed','check','sheet'):
                await pg.evaluate(f"()=>{{tab='{t}';render()}}")
                o=await pg.evaluate("()=>[document.documentElement.scrollWidth-innerWidth,document.getElementById('main').scrollWidth-document.getElementById('main').clientWidth,document.querySelector('.top').scrollWidth-document.querySelector('.top').clientWidth]")
                if any(o): print('OVERFLOW',w,t,o)
            await pg.close()
        print('A sizes done')
        # B. mocked Illustrator
        pg=await b.new_page(viewport={'width':1100,'height':760});hook(pg);await pg.add_init_script(MOCK);await pg.goto(URL);await pg.wait_for_timeout(700)
        print('B designs:',await pg.evaluate("()=>S.designs.map(d=>d.name+' '+d.w+'x'+d.h+' ab'+d.ab)"),'| thumbs',await pg.evaluate("()=>Object.keys(THUMB).length"))
        await pg.evaluate("()=>{S.job.name='Inderma-ป้ายหน้าร้าน';S.designs[2].on=false;S.opt.font='embed';S.fmt.zip=false;tab='check';render()}");await pg.wait_for_timeout(200)
        print('B checks:',await pg.evaluate("()=>checkItems().map(c=>(c.w?'! ':'ok ')+c.t)"))
        await pg.screenshot(path='out/cep_check.png')
        await pg.evaluate("()=>{tab='designs';render()}");await pg.screenshot(path='out/dark_ui.png');await pg.click('#go')
        for _ in range(100):
            await pg.wait_for_timeout(200)
            if await pg.evaluate("()=>document.querySelector('#mh b')?.textContent==='Export เสร็จแล้ว'"): break
        print('B payload:',json.dumps(await pg.evaluate("()=>window.__payload"),ensure_ascii=False))
        print('B writes:',json.dumps(await pg.evaluate("()=>window.__writes"),ensure_ascii=False))
        await pg.screenshot(path='out/cep_done.png')
        pdf=await pg.evaluate("()=>window.__pdf")
        open('out/order.pdf','wb').write(base64.b64decode(pdf))
        await pg.keyboard.press('Escape');await pg.click('#ver');await pg.wait_for_timeout(200);await pg.screenshot(path='out/cep_about.png')
        print('errors:',errs);await b.close()
asyncio.run(main())
print(subprocess.run('pdfinfo out/order.pdf | grep -E "Pages|Page size|PDF version"; pdftoppm -r 60 -png out/order.pdf out/order && ls out/order*',shell=True,capture_output=True,text=True).stdout)
