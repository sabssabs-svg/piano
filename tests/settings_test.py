import asyncio, subprocess, sys, time, os
from playwright.async_api import async_playwright
ROOT = os.environ.get('APPDIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
srv = subprocess.Popen([sys.executable,'-m','http.server','8771','-d',ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':1200,'height':900}); pg=await ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('http://localhost:8771/index.html'); await pg.keyboard.press('KeyQ'); await pg.wait_for_timeout(300)
        print('profile tag', await pg.inner_text('#profTag'), 'heads', await pg.evaluate("[...document.querySelectorAll('#setMenu .head')].map(e=>e.textContent)"))
        await pg.click('#setBtn')
        for k in ['dark']: await pg.click(f'#setMenu input[data-k={k}]')
        await pg.keyboard.press('Escape'); await pg.screenshot(path='/tmp/shots2/p_dark_single.png')
        await pg.evaluate("SR.selectPiece('bach-minuet-g-anh114')"); await pg.wait_for_function("SR.state.piece&&SR.state.piece.id==='bach-minuet-g-anh114'")
        await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/shots2/p_dark_piece.png')
        await pg.click('#setBtn'); await pg.click('#setMenu input[data-k=dark]'); await pg.click('#setMenu input[data-k=hc]'); await pg.keyboard.press('Escape')
        await pg.screenshot(path='/tmp/shots2/p_hc_piece.png')
        # autoplay off: newSet should not schedule sounds
        await pg.evaluate("SR.selectPiece('')")
        await pg.click('#setBtn'); await pg.click('#setMenu input[data-k=autoPlay]'); await pg.keyboard.press('Escape')
        n = await pg.evaluate("(()=>{let c=0;const o=SR.AudioEngine.play.bind(SR.AudioEngine);SR.AudioEngine.play=(...a)=>{c++;return o(...a)};SR.newSet();return new Promise(r=>setTimeout(()=>r(c),600))})()")
        print('sounds after new set with autoplay off:', n)
        # profiles keep separate progress
        await pg.evaluate("localStorage.setItem('sr.count','3')")
        await pg.click('#setBtn'); await pg.click('#setMenu [data-prof=Test]'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(500)
        print('after switch: tag', await pg.inner_text('#profTag'), 'count', await pg.evaluate("document.getElementById('selCount').value"), 'test settings dark?', await pg.evaluate("document.body.classList.contains('hc')"))
        await pg.keyboard.press('KeyQ'); await pg.click('#setBtn'); await pg.click('#setMenu [data-prof=Albert]'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(500)
        print('back: tag', await pg.inner_text('#profTag'), 'count', await pg.evaluate("document.getElementById('selCount').value"), 'hc kept', await pg.evaluate("document.body.classList.contains('hc')"))
        await pg.wait_for_timeout(500)
        print('service worker', await pg.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)"))
        print('ERRORS', errs)
        await b.close()
asyncio.run(main()); srv.terminate()
