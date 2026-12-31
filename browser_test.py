"""Optional UI checks with Playwright and system Chromium."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from shutil import which, copyfile
from tempfile import TemporaryDirectory
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with TemporaryDirectory() as root, ThreadingHTTPServer(
    ('127.0.0.1', 0), partial(Quiet, directory=root)
) as server, sync_playwright() as pw:
    site = Path(root) / 'games' / 'lantern-route'
    site.mkdir(parents=True)
    for asset in ('index.html', 'style.css', 'engine.js', 'app.js'):
        copyfile(asset, site / asset)
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=which('chromium'))
    print('Chromium', browser.version)
    for width in (320, 390, 1440):
        page = browser.new_page(viewport={'width': width, 'height': 800},
                                has_touch=True, reduced_motion='reduce')
        page.set_default_timeout(3000)
        errors = []
        page.on('pageerror', lambda err: errors.append(err))
        page.goto(f'http://127.0.0.1:{server.server_port}/games/lantern-route/')
        page.evaluate("localStorage.setItem('other-game', 'untouched')")
        el = page.locator
        assert el('nav button').nth(1).is_disabled()
        el('#sea button').nth(3).focus()
        page.keyboard.press('ArrowRight')
        assert el(':focus').get_attribute('aria-label').startswith('2 行 2 列')
        assert el('#best').inner_text() == '本关最佳 —'
        page.keyboard.press('Space')
        assert el('#best').inner_text() == '本关最佳 1 步'
        el('#undo').focus()
        page.keyboard.press('Enter')
        assert el('#best').inner_text() == '本关最佳 1 步'
        assert el('#next').is_disabled() and el('#undo').is_disabled()
        assert el('nav button').nth(1).is_enabled()
        assert '0 步' in el('#stats').inner_text()
        el('#sea button').nth(4).tap()
        el('#next').click()
        assert el('#undo').is_disabled()
        page.reload()
        assert '月牙湾' in el('h2').inner_text()
        before = el('#sea').inner_html()
        el('#hint').tap()
        assert el('#undo').is_disabled()
        el('.mark').tap()
        el('#hint').tap()
        assert '1 步' in el('#stats').inner_text()
        el('#undo').tap()
        assert el('#sea').inner_html() == before
        assert el('#undo').is_disabled()
        el('#hint').tap()
        el('.mark').tap()
        assert '1 步' in el('#stats').inner_text()
        el('#again').tap()
        assert '0 步' in el('#stats').inner_text()
        for level in range(2, 7):
            assert page.evaluate('document.documentElement.scrollWidth') <= width
            assert el('#sea button').first.bounding_box()['width'] >= 44
            assert el('#undo').is_disabled()
            assert el('#undo').bounding_box()['height'] >= 44
            el('#hint').tap()
            el('.mark').tap()
            el('#undo').tap()
            assert '0 步' in el('#stats').inner_text()
            for _ in range(75):
                if el('#next').is_enabled():
                    break
                el('#hint').click()
                el('.mark').click()
            assert el('#score').inner_text() == f'已通航 {level} / 6'
            assert el('#best').inner_text() == '本关最佳 ' + el('#stats').inner_text().split('　')[-1]
            el('#next').click()
        page.reload()
        assert el('#best').inner_text() == '本关最佳 21 步'
        page.once('dialog', lambda d: d.dismiss())
        el('#reset').click()
        assert '6 / 6' in el('#score').inner_text()
        assert el('#best').inner_text() == '本关最佳 21 步'
        page.once('dialog', lambda d: d.accept())
        el('#reset').click()
        page.reload()
        assert el('nav button').nth(1).is_disabled()
        assert page.evaluate("Object.keys(localStorage)") == ['other-game']
        assert page.evaluate("localStorage.getItem('other-game')") == 'untouched'
        page.evaluate("localStorage.setItem('lantern-route.v1', '2')")
        page.reload()
        assert '双星礁' in el('h2').inner_text()
        el('nav button').nth(1).click()
        assert el('#best').inner_text() == '本关最佳 —'
        for extra, expected in [(2, 6), (0, 4), (2, 4)]:
            el('#again').click()
            for _ in range(extra):
                el('#sea button').nth(2).click()
            for _ in range(4):
                el('#hint').click()
                el('.mark').click()
            assert el('#next').is_enabled()
            assert el('#best').inner_text() == f'本关最佳 {expected} 步'
            el('#undo').click()
            assert el('#best').inner_text() == f'本关最佳 {expected} 步'
        page.reload()
        el('nav button').nth(1).click()
        assert el('#best').inner_text() == '本关最佳 4 步'
        page.evaluate("localStorage.setItem('lantern-route.v1.best.2','0')")
        page.reload()
        el('nav button').nth(1).click()
        assert el('#best').inner_text() == '本关最佳 —'
        page.evaluate("localStorage.setItem('lantern-route.v1', '7')")
        page.reload()
        assert el('nav button').nth(1).is_disabled()
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
        page.reload()
        el('#sea button').nth(4).tap()
        el('#undo').tap()
        assert el('#best').inner_text() == '本关最佳 1 步'
        assert '存储不可用' in el('#save').inner_text()
        assert el('#undo').is_disabled()
        assert not errors, errors
        print(width, 'passed', flush=True)
        page.context.close()
    browser.close()
    server.shutdown()
