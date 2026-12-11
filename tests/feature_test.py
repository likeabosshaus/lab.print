# 0.1.2 features: full-size sheet viewer + settings export/import (browser mode and simulated Illustrator).
import asyncio, json, os, sys
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','..','out'); os.makedirs(OUT,exist_ok=True)
URL='file://'+os.path.abspath(os.path.join(HERE,'..','com.lab.print','index.html'))
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
MOCK="""
window.__writes={};window.__files={};
window.__adobe_cep__={getSystemPath:()=>'file:///Users/t/ext',addEventListener:()=>{},evalScript:(code,cb)=>{let r='ok';
  if(code.indexOf('"getDoc"')>0)r=JSON.stringify({name:'a.ai',saved:true,path:'/Users/t/a.ai',dir:'/Users/t',color:'CMYK',artboards:[{idx:0,name:'A',w:600,h:600,over:null}],checks:{spots:[],fonts:[]}});
  else if(code.indexOf('"pickSave"')>0)r=JSON.stringify({path:'/Users/t/Desktop/team-settings'});
  else if(code.indexOf('"pickOpen"')>0)r=JSON.stringify({path:'/Users/t/Desktop/team-settings.json'});
  setTimeout(()=>cb(r),5)}};
window.require=m=>({fs:{readFileSync:(p,e)=>window.__files[p]||'',writeFileSync:(p,d)=>{window.__writes[p]=d;window.__files[p]=d},mkdirSync:()=>{},readdirSync:()=>[],statSync:()=>({isDirectory:()=>false})},
  path:{join:(...a)=>a.join('/'),basename:p=>p.split('/').pop(),dirname:p=>p.split('/').slice(0,-1).join('/')},
  os:{platform:()=>'darwin',tmpdir:()=>'/tmp',homedir:()=>'/Users/t',userInfo:()=>({username:'tawan'})}})[m];
"""
fails=[]
def check(cond,msg):
    print(('PASS ' if cond else 'FAIL ')+msg)
    if not cond: fails.append(msg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
        errs=[]
        async def page(w,h,init=None):
            ctx=await b.new_context(viewport={'width':w,'height':h},accept_downloads=True)
            pg=await ctx.new_page()
            pg.on('pageerror',lambda e:errs.append(str(e)))
            if init: await pg.add_init_script(init)
            await pg.goto(URL); await pg.wait_for_timeout(400); return pg
        # ---- viewer, wide panel
        pg=await page(1100,760)
        await pg.click('.side .js-sheet'); await pg.wait_for_timeout(900)
        check(await pg.evaluate("vw.classList.contains('open')"),'click on the sheet opens the viewer')
        fit=await pg.evaluate("VZ.z"); w0=await pg.evaluate("vpaper.getBoundingClientRect().width")
        check(abs(w0-842*fit)<2 and w0>900,'viewer fits the panel (%.0f px wide, %d%%)'%(w0,fit*100))
        await pg.click('#vin'); await pg.click('#vin')
        w1=await pg.evaluate("vpaper.getBoundingClientRect().width")
        check(abs(w1-w0*1.5625)<3,'+ twice zooms 156%% (%.0f px)'%w1)
        await pg.click('#v100'); check(await pg.evaluate("Math.round(vpaper.getBoundingClientRect().width)")==842,'1:1 = 842 px')
        await pg.mouse.move(300,300); await pg.keyboard.down('Control'); await pg.mouse.wheel(0,-400); await pg.keyboard.up('Control'); await pg.wait_for_timeout(100)
        check(await pg.evaluate("VZ.z")>1.5,'ctrl + wheel zooms in (%.2f)'%await pg.evaluate("VZ.z"))
        sl=await pg.evaluate("vb.scrollLeft"); await pg.mouse.move(600,400); await pg.mouse.down(); await pg.mouse.move(400,300,steps=4); await pg.mouse.up()
        check(await pg.evaluate("vb.scrollLeft")>sl,'drag pans the sheet')
        await pg.screenshot(path=OUT+'/v_zoomed.png')
        await pg.click('#vfit'); await pg.screenshot(path=OUT+'/v_fit.png')
        check(await pg.evaluate("VZ.fit"),'พอดี returns to fit')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500); check(not await pg.evaluate("vw.classList.contains('open')"),'Esc closes the viewer')
        # pages
        await pg.evaluate("()=>{for(let i=0;i<4;i++)S.designs.push(newDesign('X'+i,210,297));render()}")
        await pg.click('.side .pvh .lnk'); await pg.wait_for_timeout(900)
        await pg.click('#vnext'); check(await pg.evaluate("document.getElementById('vpg').textContent")=='02 / 07','page buttons in viewer (overview + 6 designs)')
        await pg.keyboard.press('Escape')
        # ---- viewer, narrow panels
        for w,h in ((280,420),(400,760)):
            pn=await page(w,h); await pn.evaluate("()=>{tab='sheet';render()}"); await pn.click('.main .js-sheet'); await pn.wait_for_timeout(900)
            ov=await pn.evaluate("['.vh','.vf'].map(s=>{const e=document.querySelector(s);return e.scrollWidth-e.clientWidth})")
            check(ov==[0,0],'viewer bars fit at %dx%d'%(w,h))
            await pn.screenshot(path=OUT+'/v_%d.png'%w)
        # ---- settings export (browser = download)
        await pg.evaluate("()=>{P.material.push('ไวนิลทดสอบ');P.designSet.push({name:'สติกเกอร์ฉลาก 500',v:{detail:'สติกเกอร์ฉลาก',material:'สติกเกอร์ PVC',qty:'500 ใบ',sides:1,fin:['ไดคัท']}});P.bleedRule[0].bleed=4;S.opt.font='embed';saveP();saveS()}")
        await pg.click('#btnPresets'); await pg.wait_for_timeout(100)
        await pg.screenshot(path=OUT+'/presets_share.png')
        async with pg.expect_download() as dl: await pg.click('text=Export settings ↓')
        d=await dl.value; path=OUT+'/'+d.suggested_filename; await d.save_as(path)
        data=json.load(open(path,encoding='utf-8'))
        check(d.suggested_filename.startswith('LAB.PRINT_settings_') and data['app']=='LAB.PRINT' and 'ไวนิลทดสอบ' in data['presets']['material'] and data['defaults']['opt']['font']=='embed','export file has presets + defaults (%s)'%d.suggested_filename)
        # ---- import into a fresh machine (merge)
        p2=await page(400,760)
        before=await p2.evaluate("P.material.length")
        tampered=dict(data); tampered['presets']=dict(data['presets']); tampered['presets']['material']=data['presets']['material']+[123,'',' ไวนิลทดสอบ ','x'*900]
        tampered['presets']['evil']=['<script>']; tampered['defaults']=dict(data['defaults'],unit='km')
        open(OUT+'/team.json','w',encoding='utf-8').write(json.dumps(tampered,ensure_ascii=False))
        await p2.click('#btnPresets')
        async with p2.expect_file_chooser() as fc: await p2.click('text=Import settings ↑')
        await (await fc.value).set_files(OUT+'/team.json'); await p2.wait_for_timeout(300)
        await p2.screenshot(path=OUT+'/import_review.png')
        await p2.click('#mb button.btn:text-is("นำเข้า")'); await p2.wait_for_timeout(100)
        r=await p2.evaluate("({m:P.material,ds:P.designSet.map(x=>x.name),rule:P.bleedRule[0].bleed,font:S.opt.font,unit:S.unit,evil:'evil' in P})")
        check('ไวนิลทดสอบ' in r['m'] and len(r['m'])==before+2,'merge adds new materials once, trims, caps length (%d→%d)'%(before,len(r['m'])))
        check(all(isinstance(x,str) and len(x)<=200 for x in r['m']),'junk entries cleaned')
        check('สติกเกอร์ฉลาก 500' in r['ds'] and r['rule']==4 and r['font']=='embed' and r['unit']=='cm' and not r['evil'],'design set, bleed rule, defaults applied; bad unit + unknown key ignored')
        # replace mode
        n=await p2.evaluate("()=>{const s=parseSettings(JSON.stringify({app:'LAB.PRINT',kind:'settings',presets:{material:['A','B']}}));applySettings(s,{mode:'replace',rules:false,defaults:false});return [P.material.join(','),P.detail.length>0]}")
        check(n==['A,B',True],'replace only touches the sections in the file')
        # bad file
        open(OUT+'/bad.json','w').write('{"hello":1}')
        await p2.keyboard.press('Escape'); await p2.click('#btnPresets')
        async with p2.expect_file_chooser() as fc: await p2.click('text=Import settings ↑')
        await (await fc.value).set_files(OUT+'/bad.json'); await p2.wait_for_timeout(200)
        check('ไม่ใช่ไฟล์ settings' in await p2.inner_text('#mb'),'wrong file gives a clear message')
        # ---- simulated Illustrator: dialogs + fs
        pc=await page(400,760,MOCK); await pc.wait_for_timeout(300)
        await pc.click('#btnPresets'); await pc.click('text=Export settings ↓'); await pc.wait_for_timeout(200)
        w=await pc.evaluate("window.__writes")
        check(list(w)==['/Users/t/Desktop/team-settings.json'] and json.loads(w['/Users/t/Desktop/team-settings.json'])['by']=='tawan','panel: save dialog path + .json added + written')
        await pc.evaluate("()=>{window.__files['/Users/t/Desktop/team-settings.json']=%s}"%json.dumps('﻿'+json.dumps(tampered,ensure_ascii=False)))
        await pc.keyboard.press('Escape'); await pc.click('#btnPresets'); await pc.click('text=Import settings ↑'); await pc.wait_for_timeout(200)
        check('ตรวจก่อนนำเข้า' in await pc.inner_text('#mb'),'panel: open dialog → review (BOM ok)')
        await pc.keyboard.press('Escape')
        await pc.evaluate("()=>{tab='sheet';render()}"); await pc.click('.main .pvh button:has-text(\"SVG\")'); await pc.wait_for_timeout(200)
        check(any(k.endswith('.svg') for k in await pc.evaluate("Object.keys(window.__writes)")),'panel: SVG ↓ saves through the dialog')
        check(not errs,'no page errors '+str(errs[:3]))
        await b.close()
asyncio.run(main())
print('\n%d failed'%len(fails)); sys.exit(1 if fails else 0)
