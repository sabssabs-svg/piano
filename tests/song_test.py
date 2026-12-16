import asyncio, subprocess, sys, time, os
from playwright.async_api import async_playwright
ROOT = os.environ.get('APPDIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
srv = subprocess.Popen([sys.executable,'-m','http.server','8777','-d',ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
CODES = {0:'KeyA',1:'KeyW',2:'KeyS',3:'KeyE',4:'KeyD',5:'KeyF',6:'KeyT',7:'KeyG',8:'KeyY',9:'KeyH',10:'KeyU',11:'KeyJ'}
async def play_current(pg):
    await pg.wait_for_function('!SR.state.busy && SR.state.notes[SR.state.idx]')
    m = await pg.evaluate('SR.state.notes[SR.state.idx].midi'); await pg.keyboard.press(CODES[m % 12])
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1200,'height':900}); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto(f'http://localhost:8777/index.html'); await pg.keyboard.press('KeyQ'); await pg.wait_for_timeout(300)
        print('normal viewBox', await pg.evaluate("document.getElementById('staff').getAttribute('viewBox')"))
        # start Für Elise from the top, right hand, 4 notes
        await pg.evaluate("localStorage.setItem('sr.songPos', JSON.stringify({id:'beethoven-fur-elise-woo59', pos:{right:0,left:0}}))")
        await pg.select_option('#selCount','4'); await pg.check('#chkSong'); await pg.wait_for_function('SR.state.song && SR.state.notes.length'); await pg.wait_for_timeout(200)
        print('first notes', await pg.evaluate("SR.state.notes.map(n=>n.name)"), '| caption:', await pg.inner_text('#songName'))
        await pg.screenshot(path='/tmp/shots2/song_elise.png')
        for _ in range(8): await play_current(pg); await pg.wait_for_timeout(60)
        await pg.wait_for_timeout(500)
        print('next set', await pg.evaluate("SR.state.notes.map(n=>n.name)"), 'score', await pg.evaluate('SR.state.score'), '| caption:', await pg.inner_text('#songName'))
        # wrong note message names the accidental properly
        m = await pg.evaluate('SR.state.notes[SR.state.idx].midi')
        await pg.keyboard.press(CODES[(m+5)%12]); await pg.keyboard.press(CODES[(m+5)%12]); print('fb:', await pg.inner_text('#fb'))
        await play_current(pg)
        # left hand bass line, then end of piece -> another piece
        await pg.select_option('#selHand','left'); await pg.wait_for_timeout(300)
        print('left notes', await pg.evaluate("SR.state.notes.map(n=>n.name)"), 'clef', await pg.evaluate('SR.state.setClef'))
        n = await pg.evaluate('SR.state.song.lines.left.length'); await pg.evaluate(f'SR.state.song.pos.left={n}-2')
        for _ in range(12):
            if await pg.evaluate('SR.state.busy || !SR.state.notes[SR.state.idx]'): await pg.wait_for_timeout(500); continue
            await play_current(pg); await pg.wait_for_timeout(60)
        await pg.wait_for_timeout(800)
        print('after end of piece ->', await pg.evaluate('SR.state.song.id'), '|', await pg.inner_text('#songName'))
        # Another piece button
        old = await pg.evaluate('SR.state.song.id'); await pg.click('#songNext'); await pg.wait_for_timeout(600)
        print('another piece:', await pg.evaluate('SR.state.song.id'))
        # high notes (Mozart RH) get room: check every note of a piece renders without being cut off
        await pg.select_option('#selHand','right')
        await pg.evaluate("SR.state.song=null; localStorage.setItem('sr.songPos', JSON.stringify({id:'tchaikovsky-wooden-soldiers-op39-5', pos:{right:0,left:0}})); SR.state.notes=[]; SR.newSet()")
        await pg.wait_for_function("SR.state.song && SR.state.song.id==='tchaikovsky-wooden-soldiers-op39-5'")
        hi = await pg.evaluate("Math.max(...SR.state.song.lines.right.map(n=>n.midi))")
        await pg.evaluate(f"(()=>{{const L=SR.state.song.lines.right;const i=L.findIndex(n=>n.midi==={hi});SR.state.song.pos.right=i;SR.state.notes=[];SR.newSet();}})()"); await pg.wait_for_timeout(300)
        clip = await pg.evaluate("(()=>{const s=document.getElementById('staff'),vb=s.viewBox.baseVal,b=s.getBBox();return [Math.round(b.y), Math.round(vb.y)]})()")
        print('highest RH note', hi, 'content top vs viewBox top', clip)
        await pg.screenshot(path='/tmp/shots2/song_high.png')
        # untick -> random notes return, normal viewBox
        await pg.uncheck('#chkSong'); await pg.wait_for_timeout(300)
        print('unticked: random?', await pg.evaluate("SR.state.notes.every(n=>n.natural && n.midi>=60 && n.midi<=72)"), 'viewBox', await pg.evaluate("document.getElementById('staff').getAttribute('viewBox')"), 'info hidden', await pg.evaluate("document.getElementById('songInfo').classList.contains('hide')"))
        print('stats only pool', await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('sr.stats')||'{}'))"))
        print('ERRORS', errs)
        await b.close()
asyncio.run(main()); srv.terminate()
