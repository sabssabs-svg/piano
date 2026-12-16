import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
srv = subprocess.Popen([sys.executable,'-m','http.server','8768','-d', ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
CODES = {0:'KeyA',1:'KeyW',2:'KeyS',3:'KeyE',4:'KeyD',5:'KeyF',6:'KeyT',7:'KeyG',8:'KeyY',9:'KeyH',10:'KeyU',11:'KeyJ',12:'KeyK'}
async def run(ctxargs, name):
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(**ctxargs); pg=await ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('http://localhost:8768/index.html')
        touch = ctxargs.get('has_touch')
        if touch: await pg.keyboard.press('KeyQ')
        else: await pg.keyboard.press('KeyQ')
        await pg.wait_for_timeout(200)
        # open settings, tick names + highlight
        (await pg.tap('#setBtn')) if touch else (await pg.click('#setBtn'))
        await pg.wait_for_timeout(50)
        for k in ['kbNames','kbTarget']:
            loc = pg.locator(f'#setMenu input[data-k={k}]')
            (await loc.tap()) if touch else (await loc.click())
        await pg.screenshot(path=f'/tmp/shots2/k_{name}_settings.png')
        await pg.keyboard.press('Escape')
        tgt = await pg.evaluate('[...document.querySelectorAll(".key.target")].map(k=>k.querySelector(".nm").textContent)')
        cur = await pg.evaluate('SR.state.notes[SR.state.idx].letter')
        print(name, 'highlighted', tgt, 'target', cur, 'names shown', await pg.evaluate('getComputedStyle(document.querySelector(".key .nm")).display'))
        # wrong press -> red flash on that key
        m, base = await pg.evaluate('[SR.state.notes[0].midi, SR.state.setClef==="bass"?48:60]')
        wo = 1 if m-base != 1 else 3
        if touch: await pg.locator('.key').nth(wo).tap()
        else: await pg.keyboard.press(CODES[wo])
        print(name, 'wrong key class', await pg.evaluate(f'document.querySelectorAll(".key")[{wo}].className'))
        if touch: await pg.locator('.key').nth(m-base).tap()
        else: await pg.keyboard.press(CODES[m-base])
        print(name, 'right key class', await pg.evaluate(f'document.querySelectorAll(".key")[{m-base}].className'))
        await pg.screenshot(path=f'/tmp/shots2/k_{name}_fx.png')
        # resize keyboard by dragging grip
        w0 = await pg.evaluate('document.querySelector(".key.white").offsetWidth')
        box = await pg.locator('#kbGrip').bounding_box()
        await pg.mouse.move(box['x']+5, box['y']+5); await pg.mouse.down(); await pg.mouse.move(box['x']-120, box['y']+5, steps=6); await pg.mouse.up()
        w1 = await pg.evaluate('document.querySelector(".key.white").offsetWidth')
        print(name, 'key width', w0, '->', w1, 'stored', await pg.evaluate('localStorage.getItem("sr.kbKW")'))
        # settings off: green letters, wrong msg
        await pg.evaluate('''(()=>{const s=JSON.parse(localStorage.getItem("sr.settings"));return s})()''')
        # piece mode highlight
        await pg.evaluate("SR.selectPiece('bach-prelude-c-bwv846')"); await pg.wait_for_function("SR.state.piece&&SR.state.piece.id==='bach-prelude-c-bwv846'")
        await pg.wait_for_timeout(100)
        print(name, 'piece highlight', await pg.evaluate('[...document.querySelectorAll(".key.target")].map(k=>k.querySelector(".nm").textContent)'), 'req', await pg.evaluate('SR.state.steps[0].req.map(r=>r.letter)'))
        await pg.screenshot(path=f'/tmp/shots2/k_{name}_piece.png')
        print(name, 'scrollWidth', await pg.evaluate('document.documentElement.scrollWidth'), 'ERRORS', errs)
        await b.close()
async def main():
    await run({'viewport':{'width':1200,'height':900}}, 'desk')
    await run({'viewport':{'width':830,'height':690},'device_scale_factor':2.6,'is_mobile':True,'has_touch':True}, 'fold')
asyncio.run(main()); srv.terminate()
