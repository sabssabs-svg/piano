import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import asyncio, subprocess, sys, time, json
from playwright.async_api import async_playwright
srv = subprocess.Popen([sys.executable,'-m','http.server','8766','-d', ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
CODES = {0:'KeyA',1:'KeyW',2:'KeyS',3:'KeyE',4:'KeyD',5:'KeyF',6:'KeyT',7:'KeyG',8:'KeyY',9:'KeyH',10:'KeyU',11:'KeyJ',12:'KeyK'}
async def press_correct(pg):
    m, base = await pg.evaluate('[SR.state.notes[SR.state.idx].midi, SR.state.setClef==="bass"?48:60]')
    await pg.keyboard.press(CODES[m-base])
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1200,'height':900})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('http://localhost:8766/index.html'); await pg.keyboard.press('KeyQ'); await pg.wait_for_timeout(200)
        print('defaults', await pg.evaluate('[SR.state.showMode, document.getElementById("selShow").value]'))
        # 1) wrong twice -> feedback names both notes, recorded as mistake
        m = await pg.evaluate('SR.state.notes[0].midi'); wrong = 61 if m != 61 else 62
        await pg.keyboard.press(CODES[wrong-60]); await pg.wait_for_timeout(30)
        print('fb1', await pg.inner_text('#fb'))
        await pg.keyboard.press(CODES[wrong-60]); print('fb2', await pg.inner_text('#fb'))
        await pg.screenshot(path='/tmp/shots2/l_wrong.png')
        await press_correct(pg); await pg.wait_for_timeout(500)
        print('mistakes', await pg.evaluate('localStorage.getItem("sr.mistakes")'), await pg.inner_text('#btnReview'))
        # 2) auto-fade: answer one note correctly 3 times clean, its labels hide
        target = await pg.evaluate('SR.state.notes[0].midi')
        for i in range(60):
            await press_correct(pg); await pg.wait_for_timeout(380)
        st = json.loads(await pg.evaluate('localStorage.getItem("sr.stats")'))
        faded = [k for k,v in st.items() if v['streak']>=3]
        print('notes with streak>=3', faded)
        # find a state where current note faded and check labels hidden
        shown = await pg.evaluate('[document.querySelectorAll("#staff .label").length, document.getElementById("letterbox").className]')
        cur = await pg.evaluate('"treble:"+SR.state.notes[SR.state.idx].midi')
        print('current', cur, 'streak', st.get(cur,{}).get('streak'), 'labels/letterbox', shown)
        await pg.screenshot(path='/tmp/shots2/l_auto.png')
        # peek
        await pg.keyboard.press('Space'); print('after peek labels', await pg.evaluate('document.querySelectorAll("#staff .label").length'))
        # distribution: box/weights favour mistakes
        # 3) mixed clefs
        await pg.select_option('#selHand','mixed'); clefs=[]
        for i in range(30):
            clefs.append(await pg.evaluate('SR.state.setClef')); await press_correct(pg); await pg.wait_for_timeout(380)
        print('mixed clefs', ''.join(c[0] for c in clefs))
        await pg.screenshot(path='/tmp/shots2/l_mixed.png')
        # 4) review mistakes
        m, base = await pg.evaluate('[SR.state.notes[SR.state.idx].midi, SR.state.setClef==="bass"?48:60]')
        await pg.keyboard.press(CODES[(m-base+1)%12 if (m-base+1)%12 != m-base else 2]); await press_correct(pg); await pg.wait_for_timeout(400)
        await pg.click('#btnReview'); print('review', await pg.evaluate('[SR.state.review, SR.state.setClef+":"+SR.state.notes[0].midi]'), await pg.evaluate('localStorage.getItem("sr.mistakes")'))
        await press_correct(pg); await pg.wait_for_timeout(400)
        print('after review answer', await pg.evaluate('localStorage.getItem("sr.mistakes")'), await pg.evaluate('SR.state.review'), await pg.inner_text('#btnReview'))
        # 5) Handel piece
        await pg.evaluate("SR.selectPiece('handel-passacaglia-hwv432')")
        await pg.wait_for_function("SR.state.piece && SR.state.piece.id==='handel-passacaglia-hwv432'")
        bad=0
        for v in range(0,124,4):
            ok = await pg.evaluate(f"(()=>{{try{{SR.state.zoom=4;SR.state.viewStart={v};SR.renderPiece();return true}}catch(e){{return String(e)}}}})()")
            if ok is not True: bad+=1; print(v, ok)
        print('handel render errors', bad, 'hand options', await pg.evaluate('[...document.querySelectorAll("#selHand option")].filter(o=>!o.hidden).map(o=>o.value)'))
        await pg.evaluate('SR.state.viewStart=0;SR.renderPiece()'); await pg.screenshot(path='/tmp/shots2/handel.png')
        await pg.evaluate('SR.state.viewStart=40;SR.renderPiece()'); await pg.screenshot(path='/tmp/shots2/handel40.png')
        print('ERRORS', errs[:8])
        await b.close()
asyncio.run(main()); srv.terminate()
