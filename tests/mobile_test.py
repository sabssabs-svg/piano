import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
srv = subprocess.Popen([sys.executable,'-m','http.server','8767','-d', ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
SIZES = {'fold_inner': (830, 690), 'fold_inner_portrait': (690, 830), 'cover': (344, 882)}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name,(w,h) in SIZES.items():
            ctx = await b.new_context(viewport={'width':w,'height':h}, device_scale_factor=2.6, is_mobile=True, has_touch=True)
            pg = await ctx.new_page(); errs=[]
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8767/index.html')
            await pg.keyboard.press('KeyQ'); await pg.wait_for_timeout(300)
            # tap correct key on screen
            m, base = await pg.evaluate('[SR.state.notes[0].midi, SR.state.setClef==="bass"?48:60]')
            await pg.locator('.key').nth(m-base).tap(); await pg.wait_for_timeout(100)
            sc = await pg.evaluate('SR.state.score')
            await pg.screenshot(path=f'/tmp/shots2/m_{name}_single.png')
            await pg.tap('#btnPeek'); peeked = await pg.evaluate('SR.state.peek')
            # piece via menu taps
            await pg.tap('#pieceBtn'); await pg.tap('[data-c="Beethoven"]'); await pg.wait_for_timeout(100)
            await pg.screenshot(path=f'/tmp/shots2/m_{name}_menu.png')
            await pg.tap('[data-id="beethoven-fur-elise-woo59"]')
            await pg.wait_for_function("SR.state.piece && SR.state.piece.id==='beethoven-fur-elise-woo59'")
            await pg.wait_for_timeout(150)
            req = await pg.evaluate('SR.state.steps[0].req.map(r=>r.midi)')
            base = await pg.evaluate('12*Math.floor(Math.min(...SR.state.steps[0].req.map(r=>r.midi))/12)')
            await pg.locator('.key').nth(req[0]-base).tap(); step = await pg.evaluate('SR.state.step')
            await pg.screenshot(path=f'/tmp/shots2/m_{name}_piece.png')
            ow = await pg.evaluate('document.documentElement.scrollWidth')
            print(name, 'score', sc, 'peek', peeked, 'piece step', step, 'scrollWidth', ow, 'vs', w, 'errors', errs)
            await ctx.close()
        await b.close()
asyncio.run(main()); srv.terminate()
