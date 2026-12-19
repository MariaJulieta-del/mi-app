"""Recorre la demo con un navegador: entra con cada rol, abre cada pantalla, mide cuánto tarda y anota errores.

    python pruebas-demo/recorrer.py [URL] [archivo.json] [carpeta-de-capturas]

Tiempo de una pantalla = desde que se abre la dirección hasta que llegó la última respuesta del servidor
(como un visitante que entra de cero, con los archivos de la app ya en la memoria del navegador).
Necesita: pip install playwright, y Google Chrome instalado."""
import collections, json, os, sys, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
URL = (sys.argv[1] if len(sys.argv) > 1 else 'https://gymtrack-demo.vercel.app').rstrip('/')
SALIDA = sys.argv[2] if len(sys.argv) > 2 else None
CAPTURAS = sys.argv[3] if len(sys.argv) > 3 else None
VUELTAS = int(os.environ.get('VUELTAS', '2'))

DUENO = ['/', '/hoy', '/acceso', '/socios', '/socios/{socio}/perfil', '/socios/{socio}/ficha', '/membresias', '/membresias/nueva',
         '/pagos', '/pagos/nuevo', '/rutinas', '/rutinas/1', '/rutinas/nueva', '/rutinas/asignar', '/disciplinas', '/ejercicios',
         '/maquinas', '/reportes', '/notificaciones', '/auditoria', '/profesores', '/configuracion', '/cuenta', '/qr-ingreso']
PROFE = ['/hoy', '/acceso', '/socios', '/membresias', '/rutinas', '/disciplinas', '/ejercicios', '/maquinas', '/notificaciones', '/cuenta']
SOCIO = ['/', '/mi-rutina', '/mi-rutina/plantillas', '/clases', '/progreso', '/yo', '/ingreso']
ROLES = [('Dueño', 'Entrar como dueño', DUENO, 1440), ('Profesor', 'Entrar como profesor', PROFE, 1440), ('Socio', 'Entrar como socio', SOCIO, 390)]


class Medidor:
    def __init__(self, pg):
        self.pedidos, self.abiertos, self.estados, self.ultimo, self.errores = [], set(), {}, 0, []
        pg.on('request', self.empieza)
        pg.on('response', self.responde)
        pg.on('requestfinished', lambda r: self.termina(r, True))
        pg.on('requestfailed', lambda r: self.termina(r, False))
        pg.on('pageerror', lambda e: self.errores.append('JS: ' + str(e)[:160]))

    def es_api(self, r): return '/api/' in r.url and r.method != 'OPTIONS'

    def empieza(self, r):
        if self.es_api(r): self.abiertos.add(r); r._t = time.time()

    def responde(self, resp):
        if resp.request in self.abiertos: self.estados[resp.request] = resp.status

    def termina(self, r, ok):
        if r not in self.abiertos: return
        self.abiertos.discard(r); self.ultimo = time.time()
        u = urlparse(r.url); estado = self.estados.pop(r, 0)
        self.pedidos.append((r.method, u.path + ('?' + u.query if u.query else ''), estado, round((self.ultimo - r._t) * 1000)))
        if estado >= 400 and estado != 401: self.errores.append(f'{estado} {u.path}')

    def abrir(self, pg, url):
        self.pedidos, self.errores = [], []; self.abiertos.clear()
        t = self.ultimo = time.time()
        pg.goto(url, wait_until='load'); cargada = time.time()
        while time.time() - t < 60:
            pg.wait_for_timeout(50)
            if not self.abiertos and time.time() - max(self.ultimo, cargada) > 0.6: break
        return round((max(self.ultimo, cargada) - t) * 1000)


filas, fallas = [], []
with sync_playwright() as pw:
    nav = pw.chromium.launch(channel='chrome')
    for rol, boton, rutas, ancho in ROLES:
        ctx = nav.new_context(viewport={'width': ancho, 'height': 900 if ancho > 500 else 844}, locale='es-AR',
                              timezone_id='America/Argentina/Cordoba', device_scale_factor=2 if CAPTURAS else 1, has_touch=ancho < 500)
        pg = ctx.new_page(); m = Medidor(pg)
        m.abrir(pg, URL + '/')
        t = time.time()
        pg.get_by_role('button', name=boton).click()
        pg.wait_for_url(lambda u: '/login' not in u, timeout=120000)
        entrada = round((time.time() - t) * 1000)
        print(f'\n== {rol}: entrar {entrada} ms'); filas.append({'rol': rol, 'ruta': '(entrar)', 'ms': entrada, 'pedidos': []})
        pg.wait_for_timeout(2500)
        for ruta in rutas:
            r = ruta.replace('{socio}', '1'); tiempos, peds = [], []
            for v in range(VUELTAS):
                tiempos.append(m.abrir(pg, URL + r)); peds = list(m.pedidos)
            err = list(m.errores)
            if pg.get_by_text('Algo falló').count(): err.append('la pantalla mostró «Algo falló»')
            if urlparse(pg.url).path != r: err.append('redirigió a ' + urlparse(pg.url).path)
            rep = [f'{k[1]} x{n}' for k, n in collections.Counter((p[0], p[1]) for p in peds).items() if n > 1]
            filas.append({'rol': rol, 'ruta': ruta, 'ms': min(tiempos), 'pedidos': peds, 'repetidos': rep, 'errores': err})
            lenta = max(peds, key=lambda p: p[3]) if peds else None
            print(f'{min(tiempos):6d} ms  {len(peds):2d} pedidos  {ruta:28s}', f'más lento {lenta[3]} ms {lenta[1][:60]}' if lenta else '', ' REPETIDOS ' + '; '.join(rep) if rep else '', ' ERROR ' + '; '.join(err) if err else '', flush=True)
            fallas += [f'{rol} {ruta}: {e}' for e in err]
            if CAPTURAS:
                os.makedirs(CAPTURAS, exist_ok=True)
                pg.screenshot(path=os.path.join(CAPTURAS, f"{rol.lower().replace('ñ', 'n')}{ruta.replace('/', '-').replace('{socio}', '1')}.png"), full_page=bool(os.environ.get('ENTERA')))
        ctx.close()
    nav.close()
if SALIDA: json.dump(filas, open(SALIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\n{len(filas)} mediciones · {len(fallas)} errores'); [print(' -', f) for f in fallas]
