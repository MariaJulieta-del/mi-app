"""Ensaya, clic por clic, el guion de docs/presentacion/Guion_Demo.md y dice si cada paso funciona.

    python pruebas-demo/ensayar_guion.py [URL] [carpeta-de-capturas]

Usa una ventana nueva, así que trabaja sobre su propia copia de los datos: no ensucia la de nadie.
Necesita: pip install playwright, y Google Chrome instalado."""
import os, re, sys, time
from playwright.sync_api import sync_playwright, expect

sys.stdout.reconfigure(encoding='utf-8')
URL = (sys.argv[1] if len(sys.argv) > 1 else 'https://gymtrack-demo.vercel.app').rstrip('/')
CAP = sys.argv[2] if len(sys.argv) > 2 else None
ESPERA = 20000
if CAP: os.makedirs(CAP, exist_ok=True)

resultados = []
with sync_playwright() as p:
    nav = p.chromium.launch(channel='chrome')
    ctx = nav.new_context(viewport={'width': 1440, 'height': 900}, locale='es-AR', timezone_id='America/Argentina/Cordoba')
    pg = ctx.new_page()

    def ver(texto, donde=None):
        patron = texto if isinstance(texto, re.Pattern) else re.compile(re.escape(texto), re.I)
        expect((donde or pg.locator('body')).get_by_text(patron).filter(visible=True).first).to_be_visible(timeout=ESPERA)

    def boton(n, **k): return pg.get_by_role('button', name=n, **k).first
    def menu(n): pg.get_by_role('link', name=re.compile('^' + n)).first.click()

    def paso(num, que, hacer, aviso=None):
        t = time.time(); err = ''
        try:
            hacer()
            for a in ([] if aviso is None else aviso if isinstance(aviso, list) else [aviso]): ver(a)
        except Exception as e:
            err = str(e).strip().split('\n')[0][:200]
        seg = time.time() - t
        if CAP: pg.wait_for_timeout(1500); pg.screenshot(path=f'{CAP}/{num}.png')
        resultados.append(not err)
        print(f"{'✔' if not err else '✘'} {num:4s} {que}  ({seg:.1f} s){'  → ' + err if err else ''}", flush=True)

    def entrar(rol, ancho=1440, alto=900):
        if pg.url.startswith('http') and pg.evaluate("!!localStorage.getItem('gt_token')"):
            if pg.get_by_role('button', name='Cerrar sesión').count() == 0: menu('Yo')
            boton('Cerrar sesión').click()
            dlg = pg.get_by_role('dialog').or_(pg.get_by_role('alertdialog'))
            try: dlg.get_by_role('button', name=re.compile('Cerrar sesión|Salir|Sí')).first.click(timeout=2500)
            except Exception: pass
            boton(f'Entrar como {rol}').wait_for(timeout=ESPERA)
        pg.set_viewport_size({'width': ancho, 'height': alto})
        if not pg.url.startswith('http'): pg.goto(URL)
        boton(f'Entrar como {rol}').click()

    def dni(n):
        c = pg.get_by_label('DNI o ID del socio'); c.fill(n); c.press('Enter'); pg.wait_for_timeout(300)

    # ── 1. Abre el gimnasio ──
    paso('1.1', 'Entrar como dueño', lambda: entrar('dueño'), ['Socios activos', 'Máquinas con mantenimiento pendiente', 'DEMO · datos de prueba'])
    paso('1.2', 'Inicio: socios en riesgo', lambda: None, ['Socios en riesgo', 'Rocío Luna'])
    def caja_vieja():
        menu('Pagos'); ver('Quedaron cajas sin cerrar')
        pg.get_by_role('status').get_by_role('button').first.click(); pg.wait_for_timeout(1200)
    paso('1.3', 'Pagos: caja anterior sin cerrar', caja_vieja, 'Contar y cerrar')

    # ── 2. Recepción ──
    menu('Acceso')
    paso('2.1', 'Sofía: pasa y avisa que vence', lambda: dni('30100000'), ['Sofía', re.compile('vence en|vence mañana|vence hoy')])
    paso('2.2', 'Sofía otra vez: no gasta otro pase', lambda: dni('30100000'), 'Ya había ingresado hoy')
    paso('2.3', 'Mateo: le queda un pase', lambda: dni('30123757'), 'Le queda 1 pase')
    paso('2.4', 'Valentina: usó los 8 pases', lambda: dni('30115838'), re.compile('usó los 8 pases'))
    paso('2.5', 'Camila: dada de baja', lambda: dni('30147514'), 'dado de baja')
    paso('2.6', 'DNI que no existe', lambda: dni('99999999'), re.compile('no encontr|no existe|ningún socio', re.I))
    paso('2.7', 'Diego: cuota vencida', lambda: dni('30107919'), 'membresía vencida. Debe renovar')

    # ── 3. Cobro ──
    def ir_cobrar():
        menu('Pagos'); pg.get_by_role('link', name='Registrar pago').click()
        pg.get_by_placeholder(re.compile('Buscá por nombre')).fill('Diego Ram'); boton(re.compile('Diego Ramírez')).click()
    paso('3.1', 'Cobrar: elegir a Diego', ir_cobrar, ['Vencida', re.compile('Venció hace')])
    def cobrar():
        boton(re.compile('^Pase libre mensual')).click(); boton('Efectivo').click(); boton(re.compile(r'Cobrar \$')).click()
    paso('3.2', 'Cobrar el mensual en efectivo', cobrar, re.compile('registrad|cobrado|Listo', re.I))
    paso('3.3', 'Diego vuelve a pasar: verde', lambda: (menu('Acceso'), dni('30107919'), ver('ACCESO PERMITIDO')))

    # ── 4. Alta ──
    def alta():
        menu('Socios'); boton('Nuevo socio').click(); d = pg.get_by_role('dialog')
        d.get_by_label(re.compile('^Nombre')).fill('Pedro'); d.get_by_label(re.compile('^Apellido')).fill('Prueba'); d.get_by_label(re.compile('^DNI')).fill('30100000')
        d.get_by_role('button', name=re.compile('^Pase libre mensual')).click(); d.get_by_role('button', name='Efectivo').click()
    paso('4.1', 'Alta con un DNI que ya existe', lambda: (alta(), pg.get_by_role('dialog').get_by_role('button', name='Registrar y cobrar').click()), re.compile('ya existe|ya está', re.I))
    paso('4.2', 'Cerrar el alta', lambda: (pg.keyboard.press('Escape'), pg.wait_for_timeout(500)))

    # ── 5. La app del socio ──
    paso('5.1', 'Cambiar a socio', lambda: entrar('socio', 390, 844), re.compile('Buen.*Sofía'))
    def pedir():
        menu('Rutina'); boton(re.compile('Pedir una a medida')).click(); pg.get_by_label('¿Qué buscás?').select_option(label='Fuerza')
        pg.get_by_role('radio', name='3').click(); pg.get_by_label(re.compile('Algo que tu profe')).fill('Quiero mejorar la sentadilla'); boton('Enviar pedido').click()
    paso('5.2', 'Pedir una rutina a medida', pedir, 'Pediste una rutina personalizada')
    def espera():
        menu('Clases'); pg.get_by_role('article').first.wait_for(timeout=20000); pg.wait_for_timeout(500)
        for t in pg.get_by_role('tablist', name='Día').get_by_role('tab').all():
            if t.is_enabled():
                t.click(); pg.wait_for_timeout(400)
                art = pg.get_by_role('article').filter(has_text='Spinning')
                if art.count() and art.get_by_role('button', name=re.compile('Lista de espera')).count():
                    art.get_by_role('button', name=re.compile('Lista de espera')).click(); return
        raise RuntimeError('no hay Spinning completo esta semana')
    paso('5.3', 'Spinning completo: lista de espera', espera, re.compile('Salir de la espera'))

    # ── 6. El profesor ──
    paso('6.1', 'Cambiar a profesor', lambda: entrar('profesor'), 'Pedidos de rutina')
    paso('6.2', 'El profesor no ve caja ni reportes', lambda: (expect(pg.get_by_role('link', name='Reportes')).to_have_count(0), expect(pg.get_by_role('link', name='Pagos')).to_have_count(0)))
    paso('6.3', 'Escribe la dirección de caja a mano: no entra', lambda: (pg.goto(URL + '/pagos'), pg.wait_for_timeout(2000), expect(pg.get_by_text('Efectivo en caja')).to_have_count(0)))
    def pedidos():
        menu('Rutinas'); pg.get_by_role('tab', name=re.compile('Pedidos')).click()
    paso('6.4', 'Bandeja de pedidos: está Sofía', pedidos, 'Quiero mejorar la sentadilla')
    sofia = lambda: pg.get_by_role('article').filter(has_text='Sofía Martínez')
    paso('6.5', 'Tomar el pedido', lambda: sofia().get_by_role('button', name='Lo tomo').click(), None); paso('6.5b', 'Dice «Lo estás armando vos»', lambda: ver('Lo estás armando vos', sofia()))
    def descartar():
        pg.get_by_role('article').filter(has_text='Belén Peralta').get_by_role('button', name='Descartar el pedido').click()
        pg.get_by_label('Motivo').fill('no'); expect(pg.get_by_role('dialog').get_by_role('button', name='Descartar')).to_be_disabled()
    paso('6.6', 'Descartar sin motivo: no deja', descartar)
    paso('6.7', 'Volver', lambda: pg.get_by_role('dialog').get_by_role('button', name='Volver').click())
    def asignar():
        sofia().get_by_role('link', name='Asignar plantilla').click()
        boton(re.compile('Usar una plantilla')).click(); boton(re.compile('Fuerza 3 días')).click(); boton(re.compile('^Asignar')).click()
    paso('6.8', 'Asignarle «Fuerza 3 días»', asignar, re.compile('Asignar otra'))
    paso('6.9', 'Máquinas: la cinta con falla', lambda: (menu('Máquinas'), pg.get_by_role('tab', name=re.compile('Mantenimiento')).or_(boton(re.compile('^Mantenimiento'))).first.click()), re.compile('se frena sola'))

    # ── 7. Vuelve el socio ──
    def vuelve(): pg.keyboard.press('Escape'); entrar('socio', 390, 844); menu('Rutina')
    paso('7.1', 'Sofía ve la rutina nueva', vuelve, ['Fuerza 3 días', re.compile('Tu profe te armó')])
    paso('7.2', 'Tocar Entrenar', lambda: pg.get_by_role('link', name='Entrenar').first.click(), re.compile('serie|calentamiento|entrada en calor', re.I))

    # ── 8. Cierre del día ──
    def cierre():
        pg.goto(URL + '/yo'); pg.wait_for_timeout(1500); entrar('dueño'); menu('Pagos'); ver('Efectivo en caja')
    paso('8.1', 'Volver como dueño: caja de hoy con el cobro de Diego', cierre, ['Cobros en efectivo', '$28.000'])
    def gasto(): pg.get_by_role('button', name='Agregar').click()
    paso('8.2', 'Agregar un gasto vacío', gasto, 'Faltan datos')
    def contar():
        c = pg.locator('#caja-contado'); debe = int(re.sub(r'\D', '', c.get_attribute('placeholder').split(',')[0])); c.fill(str(debe - 1000)); pg.wait_for_timeout(300)
    paso('8.3', 'Contar $1.000 de menos', contar, re.compile('Falta', re.I))
    paso('8.4', 'Cerrar sin explicar: pide la nota', lambda: (pg.locator('#caja-obs').scroll_into_view_if_needed(), expect(boton('Cerrar caja de hoy')).to_be_disabled()))
    def cerrar():
        pg.locator('#caja-obs').fill('Vuelto mal dado a la mañana'); boton('Cerrar caja de hoy').click()
        try: pg.get_by_role('dialog').or_(pg.get_by_role('alertdialog')).get_by_role('button', name=re.compile('Cerrar')).last.click(timeout=2500)
        except Exception: pass
    paso('8.5', 'Cerrar con la nota', cerrar, 'Caja cerrada')
    paso('8.6', 'Auditoría: quedó todo', lambda: menu('Auditoría'), ['Diego Ramírez', re.compile('Cerró la caja', re.I)])
    paso('8.7', 'Reportes', lambda: menu('Reportes'), ['Ingresos por mes', 'Planes más vendidos'])
    nav.close()

mal = resultados.count(False)
print(f'\n{len(resultados)} pasos · {mal} con problemas')
sys.exit(1 if mal else 0)
