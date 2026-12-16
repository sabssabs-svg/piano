import asyncio, subprocess, sys, time, os
from playwright.async_api import async_playwright
ROOT = os.environ.get('APPDIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
srv = subprocess.Popen([sys.executable,'-m','http.server','8772','-d',ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
CODES = {0:'KeyA',1:'KeyW',2:'KeyS',3:'KeyE',4:'KeyD',5:'KeyF',6:'KeyT',7:'KeyG',8:'KeyY',9:'KeyH',10:'KeyU',11:'KeyJ',12:'KeyK'}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for name,args in [('desk',{'viewport':{'width':1200,'height':900}}),('cover',{'viewport':{'width':344,'height':882},'is_mobile':True,'has_touch':True,'device_scale_factor':2.6})]:
            ctx=await b.new_context(**args); pg=await ctx.new_page(); errs=[]; t=args.get('has_touch')
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
            act = (lambda sel: pg.tap(sel)) if t else (lambda sel: pg.click(sel))
            await pg.goto('http://localhost:8772/index.html'); await pg.keyboard.press('KeyQ'); await pg.wait_for_timeout(200)
            # play a few notes with gaps
            for i in range(6):
                m, base = await pg.evaluate('[SR.state.notes[SR.state.idx].midi, SR.state.setClef==="bass"?48:60]')
                if i == 2: await pg.keyboard.press(CODES[(m-base+2)%12])
                await pg.keyboard.press(CODES[m-base]); await pg.wait_for_timeout(450)
            # piece: finish a view in practice bar mode
            await pg.evaluate("SR.selectPiece('bach-minuet-g-anh114')"); await pg.wait_for_function("SR.state.piece&&SR.state.piece.id==='bach-minuet-g-anh114'")
            for _ in range(20):
                req = await pg.evaluate('SR.state.steps[SR.state.step] && !SR.state.busy ? SR.state.steps[SR.state.step].req.filter(r=>!r.done).map(r=>r.midi) : []')
                if not req: break
                for mm in req: await pg.keyboard.press(CODES[mm % 12])
            await pg.wait_for_timeout(1700)
            await act('#counter'); await pg.wait_for_timeout(200)
            txt = await pg.inner_text('#progBody')
            print(name, '|', ' / '.join(l for l in txt.splitlines() if l.strip())[:420])
            await pg.screenshot(path=f'/tmp/shots2/prog_{name}.png')
            await pg.keyboard.press('Escape')
            # create a profile
            await act('#setBtn'); await act('#profAdd'); await pg.fill('#profName', 'Albert'); await act('#profOk')
            print(name, 'dup error:', await pg.inner_text('#profErr'))
            await pg.fill('#profName', 'Sam 2'); await act('#profOk'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(400)
            print(name, 'now', await pg.inner_text('#profTag'), 'profiles', await pg.evaluate("[...document.querySelectorAll('#setMenu [data-prof]')].map(b=>b.textContent)"), 'log empty', await pg.evaluate("localStorage.getItem('sr.Sam 2.log')"))
            await pg.keyboard.press('KeyQ'); await act('#setBtn'); await pg.screenshot(path=f'/tmp/shots2/prof_{name}.png')
            await act('#profDel'); await act('#profDel'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(400)
            print(name, 'after remove', await pg.inner_text('#profTag'), await pg.evaluate("localStorage.getItem('sr.profiles')"), 'albert log kept', bool(await pg.evaluate("localStorage.getItem('sr.log')")))
            print(name, 'ERRORS', errs)
            await ctx.close()
        await b.close()
asyncio.run(main()); srv.terminate()
