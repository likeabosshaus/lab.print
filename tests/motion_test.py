# 0.1.4: motion only — the panel at rest must look the same as 0.1.3; state changes animate; update chip blinks.
import asyncio, os, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageChops
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','..','out'); os.makedirs(OUT,exist_ok=True)
NEW='file://'+os.path.abspath(os.path.join(HERE,'..','com.lab.print','index.html')); OLD=os.environ.get('OLD','file:///tmp/old_index.html')
fails=[]
def check(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
FILL="()=>{S.job.name='ทดสอบ';S.designs[0].fin=['ไดคัท'];render()}"
async def shots(b,url,tag):
    out=[]
    for w,h in ((400,760),(1100,760),(300,520)):
        pg=await b.new_page(viewport={'width':w,'height':h})
        await pg.goto(url); await pg.wait_for_timeout(400); await pg.evaluate(FILL)
        for t in ('job','designs','files','bleed','check','sheet'):
            await pg.evaluate("t=>{tab=t;lastTab=t;render()}",t); await pg.wait_for_timeout(350)
            # hide the version chip (its text changes between versions)
            await pg.evaluate("()=>{const v=document.getElementById('ver');if(v)v.style.visibility='hidden'}")
            f='%s/rest_%s_%d_%s.png'%(OUT,tag,w,t); await pg.screenshot(path=f); out.append(f)
        await pg.close()
    return out
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'])
        A=await shots(b,OLD,'old'); B=await shots(b,NEW,'new'); worst=0
        for fa,fb in zip(A,B):
            ia,ib=Image.open(fa).convert('RGB'),Image.open(fb).convert('RGB'); W,H=ia.size
            d=ImageChops.difference(ia.crop((0,40,W,H)),ib.crop((0,40,W,H))); bb=d.getbbox()
            n=sum(1 for px in d.getdata() if max(px)>24)
            if n>worst: worst=n
            if n>30: print('  diff',os.path.basename(fb),n,bb)
        check(worst<=30,'at rest the panel (below the top bar) looks the same as 0.1.3 (max %d differing px over 18 screens)'%worst)
        pg=await b.new_page(viewport={'width':1100,'height':760}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(NEW); await pg.wait_for_timeout(400)
        cnt="()=>document.getAnimations().filter(a=>a.playState==='running').length"
        await pg.click('#tabs button:nth-of-type(3)'); n1=await pg.evaluate(cnt); check(n1>=2,'tab change slides content + pill (%d anims)'%n1)
        await pg.wait_for_timeout(700)
        await pg.click('.fr:nth-of-type(4)'); check(await pg.evaluate(cnt)>=1,'format checkbox pops')
        await pg.wait_for_timeout(600)
        await pg.click('#unitseg button:nth-of-type(1)'); w=await pg.evaluate("()=>document.querySelector('#unitseg .pill').getAnimations().length"); check(w==1,'unit pill slides')
        await pg.wait_for_timeout(700)
        await pg.click('.main .sw'); check(await pg.evaluate("()=>document.querySelector('.main .sw .knob').getAnimations().length")==1,'switch knob springs')
        await pg.wait_for_timeout(700)
        l=await pg.evaluate("()=>{const s=document.querySelector('#unitseg'),p=s.querySelector('.pill'),b=s.querySelector('button.on');return [p.offsetLeft,b.offsetLeft,p.offsetWidth,b.offsetWidth]}")
        check(l[0]==l[1] and l[2]==l[3],'pill settles exactly on the selected button %s'%l)
        await pg.click('#btnPresets'); check(await pg.evaluate("()=>ov.getAnimations().length+mb.getAnimations().length")>=2,'overlay slides up')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(80); check(await pg.evaluate("ov.classList.contains('open')"),'overlay still visible while closing')
        await pg.wait_for_timeout(400); check(not await pg.evaluate("ov.classList.contains('open')"),'overlay closed after the animation')
        await pg.click('.side .js-sheet'); await pg.wait_for_timeout(60)
        check(await pg.evaluate("()=>vpaper.getAnimations().length")>=1,'viewer zooms out of the preview')
        await pg.wait_for_timeout(900); check(await pg.evaluate("()=>{const r=vpaper.getBoundingClientRect();return Math.abs(r.width-842*VZ.z)<2}"),'viewer settles at fit size')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500); check(not await pg.evaluate("vw.classList.contains('open')"),'viewer zooms back and closes')
        await pg.evaluate("()=>{UPD={version:'9.9.9',files:[]};verChip()}"); await pg.wait_for_timeout(50)
        an=await pg.evaluate("()=>getComputedStyle(document.getElementById('ver')).animationName"); txt=await pg.inner_text('#ver')
        check(an=='lp-blink' and '9.9.9' in txt,'update chip blinks (%s, "%s")'%(an,txt))
        await pg.screenshot(path=OUT+'/upd_chip.png',clip={'x':0,'y':0,'width':360,'height':40})
        # narrow panel: update chip stays visible
        await pg.set_viewport_size({'width':280,'height':600}); await pg.wait_for_timeout(100)
        check(await pg.evaluate("()=>{const v=document.getElementById('ver'),t=document.querySelector('.top');return v.offsetWidth>0&&t.scrollWidth<=t.clientWidth}"),'update chip visible at 280 px and the top bar still fits')
        # reduced motion: nothing animates
        rm=await b.new_page(viewport={'width':400,'height':760},reduced_motion='reduce'); await rm.goto(NEW); await rm.wait_for_timeout(300)
        await rm.click('#tabs button:nth-of-type(2)'); await rm.click('#unitseg button:nth-of-type(3)')
        check(await rm.evaluate(cnt)==0,'reduced motion → no animations')
        # dark theme: panel changes, the order sheet does not
        th=await b.new_page(viewport={'width':1100,'height':760}); await th.goto(NEW); await th.wait_for_timeout(400); await th.evaluate(FILL)
        svgL=await th.evaluate("sheetSVG(0)"); bgL=await th.evaluate("()=>getComputedStyle(document.querySelector('.side .js-sheet')).backgroundColor")
        await th.click('#theme'); await th.wait_for_timeout(500)
        check(await th.evaluate("document.documentElement.dataset.theme")=='dark' and await th.evaluate("()=>getComputedStyle(document.body).backgroundColor")=='rgb(21, 21, 21)','theme button switches the panel to dark')
        check(await th.evaluate("sheetSVG(0)")==svgL and await th.evaluate("()=>getComputedStyle(document.querySelector('.side .js-sheet')).backgroundColor")==bgL,'order sheet identical in dark theme (preview + what goes into the PDF)')
        await th.screenshot(path=OUT+'/dark_1100.png')
        for t2 in ('designs','files','check'):
            await th.set_viewport_size({'width':400,'height':760}); await th.evaluate("t=>{tab=t;render()}",t2); await th.wait_for_timeout(450); await th.screenshot(path=OUT+'/dark_400_%s.png'%t2)
        await th.click('#btnPresets'); await th.wait_for_timeout(450); await th.screenshot(path=OUT+'/dark_presets.png'); await th.keyboard.press('Escape'); await th.wait_for_timeout(300)
        await th.reload(); await th.wait_for_timeout(300)
        check(await th.evaluate("document.documentElement.dataset.theme")=='dark','theme remembered after reopening')
        await th.click('#theme'); await th.wait_for_timeout(450)
        check(await th.evaluate("document.documentElement.dataset.theme") is None,'back to light')
        check(not errs,'no page errors '+str(errs[:2]))
        await b.close()
asyncio.run(main()); print('\n%d failed'%len(fails)); sys.exit(1 if fails else 0)
