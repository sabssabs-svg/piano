import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import asyncio, subprocess, sys, time, json
from playwright.async_api import async_playwright
APP = ROOT
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
CODES = {0:'KeyA',1:'KeyW',2:'KeyS',3:'KeyE',4:'KeyD',5:'KeyF',6:'KeyT',7:'KeyG',8:'KeyY',9:'KeyH',10:'KeyU',11:'KeyJ'}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1200, 'height': 1000})
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html')
        await pg.keyboard.press('KeyQ')  # start
        await pg.wait_for_timeout(300)
        # Stage 1: play correct note, screenshot green letter
        m = await pg.evaluate('SR.state.notes[0].midi')
        await pg.keyboard.press(CODES[(m-60)%12] if m < 72 else 'KeyK')
        await pg.wait_for_timeout(100)
        await pg.screenshot(path='/tmp/shots2/s1_green.png')
        print('stage1 score', await pg.evaluate('SR.state.score'), 'fx', await pg.evaluate("document.querySelectorAll('#staff .ok-letter').length"))
        res = {}
        for pid in ['bach-prelude-c-bwv846','bach-invention-1-bwv772','beethoven-fur-elise-woo59','chopin-prelude-op28-4','haydn-sonata-hob16-27-1','mozart-sonata-k545-1','satie-gymnopedie-1','scarlatti-sonata-k11','tchaikovsky-wooden-soldiers-op39-5']:
            await pg.evaluate(f"SR.selectPiece('{pid}')")
            await pg.wait_for_function('SR.state.piece && SR.state.piece.id === SR.state.pieceId', timeout=5000)
            # render every view of the piece at zoom 4 to catch rendering errors
            await pg.evaluate("SR.state.zoom=4; SR.renderPiece()")
            n = await pg.evaluate('SR.state.piece.measures.length')
            t0 = time.time(); bad = 0
            for v in range(0, n, 4):
                ok = await pg.evaluate(f"(()=>{{try{{SR.state.viewStart={v};SR.renderPiece();return SR.state.steps.length>=0}}catch(e){{return String(e)}}}})()")
                if ok is not True: bad += 1; print(pid, v, ok)
            res[pid] = (n, bad, round((time.time()-t0)/max(1,n/4)*1000,1))
            await pg.evaluate("SR.state.viewStart=0; SR.state.zoom=2; SR.renderPiece()")
            await pg.screenshot(path=f'/tmp/shots2/{pid}.png')
        print(json.dumps(res))
        # Gameplay on Bach prelude, right hand, play the first 5 steps
        await pg.evaluate("SR.selectPiece('bach-prelude-c-bwv846')")
        await pg.wait_for_function('SR.state.piece && SR.state.piece.id === SR.state.pieceId && SR.state.steps.length > 0')
        for i in range(5):
            req = await pg.evaluate('SR.state.steps[SR.state.step].req.filter(r=>!r.done).map(r=>r.midi)')
            for mm in req: await pg.keyboard.press(CODES[mm % 12])
        await pg.keyboard.press('KeyW')  # wrong
        await pg.wait_for_timeout(60)
        await pg.screenshot(path='/tmp/shots2/play_bach.png')
        print('after 5 steps', await pg.evaluate('[SR.state.step, SR.state.score]'))
        await pg.keyboard.press('KeyR')
        print('after reset', await pg.evaluate('SR.state.step'))
        # Both hands, show notes off, zoom 4, Für Elise
        await pg.select_option('#selHand', 'both'); await pg.select_option('#selShow', 'off')
        await pg.evaluate("SR.selectPiece('beethoven-fur-elise-woo59')")
        await pg.wait_for_function('SR.state.piece && SR.state.piece.id === SR.state.pieceId && SR.state.steps.length > 0')
        await pg.click('#btnZoomOut'); await pg.click('#btnZoomOut')
        await pg.wait_for_timeout(100)
        await pg.screenshot(path='/tmp/shots2/elise_both_4.png')
        # full song mode advances
        await pg.select_option('#selMode', 'song'); await pg.evaluate('SR.setZoom(-5)')
        for _ in range(40):
            s = await pg.evaluate('SR.state.steps[SR.state.step] ? SR.state.steps[SR.state.step].req.filter(r=>!r.done).map(r=>r.midi) : []')
            for mm in s: await pg.keyboard.press(CODES[mm % 12])
            await pg.wait_for_timeout(5)
            if await pg.evaluate('SR.state.busy'): await pg.wait_for_timeout(500)
        print('full song viewStart', await pg.evaluate('SR.state.viewStart'))
        # menu hover
        await pg.click('#pieceBtn'); await pg.hover('[data-c="Mozart"]'); await pg.wait_for_timeout(400)
        await pg.screenshot(path='/tmp/shots2/menu.png')
        # resize drag
        await pg.keyboard.press('Escape')
        box = await pg.locator('#grip').bounding_box()
        await pg.mouse.move(box['x']+8, box['y']+8); await pg.mouse.down(); await pg.mouse.move(box['x']-200, box['y']-100, steps=5); await pg.mouse.up()
        print('frame width after drag', await pg.evaluate("$=document.getElementById('frame').offsetWidth"))
        # latency: sample onsets
        print('onsets ms', await pg.evaluate("SR.AudioEngine.samples.map(s=>Math.round(s.start*1000))"), 'mode', await pg.evaluate('SR.AudioEngine.mode'))
        print('ERRORS', errs[:10])
        await b.close()
asyncio.run(main()); srv.terminate()
