"""Opens an installed Maple Intelligence (friends edition) on this computer and checks the activation screen:
the window opens, an MI- request code is shown, tracking does not start without an activation, and the same code
comes back after a restart. Takes a screenshot. Usage: open_check.py <app executable> <name>"""
import asyncio, json, os, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright

exe, name = sys.argv[1], sys.argv[2]
ud = tempfile.mkdtemp()
res = {}

def launch(port):
    return subprocess.Popen([exe, f'--remote-debugging-port={port}'], env={**os.environ, 'MI_USERDATA': ud}, stdout=open(f'app-{name}.log', 'a'), stderr=subprocess.STDOUT)

async def page(pw, port):
    for _ in range(90):
        try:
            b = await pw.chromium.connect_over_cdp(f'http://127.0.0.1:{port}')
            for c in b.contexts:
                for pg in c.pages:
                    if 'ui/index.html' in pg.url: return b, pg
            await b.close()
        except Exception: pass
        await asyncio.sleep(1)
    raise RuntimeError('no window')

def stop(p):
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()
    time.sleep(2)

async def main():
    async with async_playwright() as pw:
        t0 = time.time(); p = launch(9511)
        try:
            b, pg = await page(pw, 9511)
            res['opens'] = True; res['seconds to window'] = round(time.time() - t0, 1)
            await pg.wait_for_timeout(3000)
            v = await pg.evaluate('window.mi.license()')
            res['activation screen'] = v['required'] and not v['usable'] and await pg.locator('.acc-gate').count() == 1
            res['MI- request code'] = v['request'].startswith('MI-')
            r = await pg.evaluate('window.mi.start()')
            res['no tracking without activation'] = bool(r.get('blocked'))
            st = await pg.evaluate('window.mi.state()')
            res['platform'] = st.get('platform')
            await pg.screenshot(path=f'shot-{name}.png')
            await b.close(); stop(p)
            p = launch(9512); b, pg = await page(pw, 9512); await pg.wait_for_timeout(2500)
            res['same code after restart'] = (await pg.evaluate('window.mi.license()'))['request'] == v['request']
            await b.close(); stop(p)
        except Exception as e:
            res['opens'] = res.get('opens', False); res['error'] = repr(e); stop(p)
    ok = all(v for k, v in res.items() if k not in ('seconds to window', 'platform', 'error')) and 'error' not in res
    print(json.dumps(res, ensure_ascii=False))
    json.dump(res, open(f'open-{name}.json', 'w'), indent=1)
    sys.exit(0 if ok else 1)

asyncio.run(main())
