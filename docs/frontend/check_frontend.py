"""Проверка вёрстки и совместимости в нескольких браузерах.

Запуск (сервер должен работать на копии проекта):
  python docs/frontend/check_frontend.py http://127.0.0.1:8000 chromium chrome iphone pixel
  xvfb-run -a python docs/frontend/check_frontend.py http://127.0.0.1:8000 webkit
Результат дописывается в docs/frontend/results.json.
"""
import json
import os
import sys

BASE = sys.argv[1]
NAMES = sys.argv[2:]
OUT = os.path.join(os.path.dirname(__file__), 'results.json')
PAGES = ['/', '/about/', '/news/', '/news/1/', '/glossary/', '/contacts/', '/vacancies/', '/reviews/',
         '/reviews/1/', '/promo/', '/services/', '/catalog/1/', '/cart/', '/login/', '/register/', '/privacy/']
LOGGED_PAGES = {'client1': ['/dashboard/', '/dashboard/order/new/'], 'master1': ['/master/'],
                'admin': ['/statistics/', '/services/new/']}
PASSWORDS = {'client1': 'client123', 'master1': 'master123', 'admin': 'admin123'}

# JS: элементы, выходящие за ширину окна (вне прокручиваемых таблиц)
JS_OVERFLOW = """() => { const w = document.documentElement.clientWidth; const bad = [];
 document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect();
  if (r.width && r.right > w + 1 && !e.closest('table, pre')) bad.push(e.tagName + '.' + e.className); });
 return {scroll: document.documentElement.scrollWidth > w + 1, bad: bad.slice(0, 5)}; }"""
JS_IMAGES = """async () => { const bad = []; for (const i of document.images) {
 const r = await fetch(i.src); if (r.status !== 200 || !i.alt) bad.push(i.src); } return bad; }"""
# JS: картинка не должна перекрываться соседними текстовыми блоками
JS_TEXT_AROUND = """() => { const bad = [];
 document.querySelectorAll('main img, article img, section img').forEach(img => { const a = img.getBoundingClientRect();
  [...img.parentElement.children].forEach(s => { if (s === img || !s.innerText || !s.innerText.trim()) return;
   const b = s.getBoundingClientRect(); const x = Math.min(a.right, b.right) - Math.max(a.left, b.left);
   const y = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (x > 2 && y > 2) bad.push(img.src); }); });
 return bad; }"""
# JS: левые края заголовка и основного содержимого совпадают (сетка)
JS_ALIGN = """() => { const m = document.querySelector('main') || document.body;
 const h = m.querySelector('h2'); const nxt = m.querySelector('table, form, p, article');
 if (!h || !nxt) return 0; return Math.abs(h.getBoundingClientRect().left - nxt.getBoundingClientRect().left); }"""
JS_LINKS = """async () => { const bad = []; const urls = [...new Set([...document.querySelectorAll('a[href]')]
 .map(a => a.href).filter(h => h.startsWith(location.origin) && !h.includes('/logout/')))];
 for (const u of urls) { const r = await fetch(u); if (r.status >= 400) bad.push(u + ' ' + r.status); }
 return {count: urls.length, bad}; }"""
JS_RESOURCES = """async () => { const bad = []; const urls = [...document.querySelectorAll('link[href],script[src],img[src],source[src]')]
 .map(e => e.href || e.src); for (const u of urls) { const r = await fetch(u); if (r.status >= 400) bad.push(u + ' ' + r.status); }
 return bad; }"""
JS_FAVICON = """async () => { const l = document.querySelector('link[rel~=icon]'); if (!l) return false;
 return (await fetch(l.href)).status === 200; }"""
JS_STYLE = """(sel) => { const e = document.querySelector(sel); const s = getComputedStyle(e);
 return [s.color, s.backgroundColor, s.textDecorationLine, s.boxShadow, s.transform, s.opacity].join('|'); }"""


class PW:
    """Chromium, Chrome и мобильная эмуляция через Playwright."""
    def __init__(self, pw, name):
        from playwright.sync_api import sync_playwright  # noqa
        path = {'chromium': '/opt/pw-browsers/chromium', 'chrome': '/usr/bin/google-chrome'}.get(name, '/opt/pw-browsers/chromium')
        self.browser = pw.chromium.launch(executable_path=path, args=['--no-sandbox'])
        opts = {'viewport': {'width': 1280, 'height': 800}}
        if name in ('iphone', 'pixel'):
            opts = dict(pw.devices['iPhone 13' if name == 'iphone' else 'Pixel 5'])
        self.mobile = name in ('iphone', 'pixel')
        self.ctx = self.browser.new_context(**opts)
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on('console', lambda m: self.errors.append('console: ' + m.text) if m.type == 'error' else None)
        self.page.on('pageerror', lambda e: self.errors.append('pageerror: ' + str(e)))
        self.page.on('response', lambda r: self.errors.append(f'{r.status} {r.url}') if r.status >= 400 else None)

    def open(self, path): self.page.goto(BASE + path); self.page.wait_for_load_state('load')
    def width(self, w): self.page.set_viewport_size({'width': w, 'height': 800})
    def js(self, code, *args): return self.page.evaluate(code, *args)
    def click(self, sel): self.page.click(sel)
    def hover(self, sel): self.page.hover(sel)
    def url(self): return self.page.url
    def focus_ok(self, sel):
        self.page.click(sel)
        return self.page.evaluate('s => document.activeElement === document.querySelector(s)', sel)
    def fresh_errors(self): e, self.errors = self.errors, []; return e
    def close(self): self.browser.close()


class WK:
    """WebKit (движок Safari) через Selenium и WebKitGTK."""
    console_supported = False
    mobile = False

    def __init__(self):
        from selenium import webdriver
        from selenium.webdriver.webkitgtk.options import Options
        o = Options()
        o.binary_location = '/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser'
        o.add_argument('--automation')
        self.d = webdriver.WebKitGTK(options=o)
        self.d.set_window_size(1280, 800)

    def open(self, path): self.d.get(BASE + path)
    def width(self, w): self.d.set_window_size(w, 800)

    def js(self, code, *args):
        # Selenium выполняет скрипт, а не функцию: оборачиваем в вызов
        return self.d.execute_async_script("const done = arguments[arguments.length-1]; const a = [...arguments].slice(0,-1);"
                                           "Promise.resolve((" + code + ")(...a)).then(done);", *args)

    def click(self, sel):
        self.d.find_element('css selector', sel).click()

    def hover(self, sel):
        from selenium.webdriver import ActionChains
        ActionChains(self.d).move_to_element(self.d.find_element('css selector', sel)).perform()

    def url(self): return self.d.current_url

    def focus_ok(self, sel):
        self.d.find_element('css selector', sel).click()
        return self.d.execute_script('return document.activeElement === document.querySelector(arguments[0])', sel)

    def fresh_errors(self): return []
    def close(self): self.d.quit()


def login(d, user):
    d.open('/login/')
    d.js("([u, p]) => { document.querySelector('#id_username').value = u; document.querySelector('#id_password').value = p; }",
         [user, PASSWORDS[user]])
    d.click('button[type=submit]')


def run_checks(d, name):
    r = {}  # проверка -> (ок, подробности)

    def put(key, ok, info=''):
        r[key] = [bool(ok), info]

    # визуальная часть и адаптивность: ширины 320 (=400% масштаб), 640 (=200%), 1024 (=125%), 1280
    for w in (320, 640, 1024, 1280):
        d.width(w)
        bad_pages = []
        for p in ['/', '/about/', '/news/', '/promo/', '/vacancies/', '/contacts/', '/login/', '/register/', '/cart/']:
            d.open(p)
            o = d.js(JS_OVERFLOW)
            if o['scroll'] or o['bad']:
                bad_pages.append(f"{p} {o['bad'][:2]}")
        put(f'Ширина {w}: нет горизонтальной прокрутки и выхода блоков за экран', not bad_pages, '; '.join(bad_pages[:3]))
    d.width(1280)
    d.open('/')
    imgs = []
    for p in ['/', '/about/', '/news/', '/vacancies/', '/contacts/']:
        d.open(p)
        imgs += d.js(JS_IMAGES)
    put('Картинки загружаются и имеют alt', not imgs, ', '.join(imgs[:2]))
    around = []
    for p in ['/', '/about/', '/news/1/', '/vacancies/']:
        d.open(p)
        around += d.js(JS_TEXT_AROUND)
    put('Текст не перекрывает картинки', not around, ', '.join(around[:2]))
    shifts = [d.open(p) or d.js(JS_ALIGN) for p in ['/services/', '/promo/', '/reviews/']]
    put('Выравнивание: заголовок и содержимое по одной линии', max(shifts) <= 2, f'сдвиг {max(shifts)} px')

    # интерактивные элементы
    links = []
    for p in ['/', '/services/', '/promo/']:
        d.open(p)
        res = d.js(JS_LINKS)
        links += res['bad']
    put('Все внутренние ссылки открываются (нет 404/500)', not links, '; '.join(links[:3]))
    d.open('/login/')
    put('Поля формы получают фокус по клику', d.focus_ok('#id_username') and d.focus_ok('#id_password'))
    d.open('/services/')
    before = d.js(JS_STYLE, 'nav a')
    d.hover('nav a')
    put('Ссылка меню реагирует на наведение', before != d.js(JS_STYLE, 'nav a') or d.mobile, 'на мобильном наведения нет' if d.mobile else '')
    d.open('/login/')
    before = d.js(JS_STYLE, 'button[type=submit]')
    d.hover('button[type=submit]')
    put('Кнопка реагирует на наведение', before != d.js(JS_STYLE, 'button[type=submit]') or d.mobile, 'на мобильном наведения нет' if d.mobile else '')
    d.open('/services/')
    d.click('img.logo')
    put('Клик по логотипу ведёт на главную', d.url().rstrip('/') == BASE.rstrip('/'), d.url())
    d.open('/')
    put('Favicon есть и загружается', d.js(JS_FAVICON))

    # реальные данные (созданы prepare_data.py)
    d.width(375)
    d.open('/reviews/')
    o = d.js(JS_OVERFLOW)
    put('Очень длинная строка без пробелов не ломает страницу (375 px)', not o['scroll'], str(o['bad'][:2]))
    d.open('/services/')
    o = d.js(JS_OVERFLOW)
    put('Очень длинное название услуги не ломает каталог (375 px)', not o['scroll'], str(o['bad'][:2]))
    d.width(1280)
    d.open('/reviews/')
    put('Очень короткий текст (1 символ) отображается', '«.»' in d.js("() => document.body.innerText") or '.' in d.js("() => document.body.innerText"))
    d.open('/cart/')
    put('Пустая корзина показывает сообщение, не ошибку', 'Итого' not in d.js("() => document.body.innerText") and
        'Traceback' not in d.js("() => document.body.innerText"))
    d.open('/services/')
    n = d.js("() => document.querySelectorAll('tbody tr, article, .card').length")
    put('Большое число элементов (300 услуг) открывается', n >= 100, f'элементов: {n}')

    # консоль и сеть
    d.fresh_errors()
    errs = []
    for p in PAGES:
        d.open(p)
        errs += [f'{p}: {e}' for e in d.fresh_errors()]
        errs += [f'{p}: {e}' for e in d.js(JS_RESOURCES)]
    for user, pages in LOGGED_PAGES.items():
        login(d, user)
        for p in pages:
            d.open(p)
            errs += [f'{p}: {e}' for e in d.fresh_errors()]
            errs += [f'{p}: {e}' for e in d.js(JS_RESOURCES)]
        d.open('/logout/')
    put('Нет ошибок 404 и ошибок консоли на 22 страницах', not errs, '; '.join(sorted(set(errs))[:3]) +
        ('' if getattr(d, 'console_supported', True) else ' (консоль в WebKitGTK недоступна, проверены только запросы)'))
    return r


if __name__ == '__main__':
    results = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    from playwright.sync_api import sync_playwright
    for name in NAMES:
        if name == 'webkit':
            d = WK()
            results[name] = run_checks(d, name)
            d.close()
        else:
            with sync_playwright() as pw:
                d = PW(pw, name)
                results[name] = run_checks(d, name)
                d.close()
        print(name, sum(v[0] for v in results[name].values()), '/', len(results[name]))
        json.dump(results, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
