"""Genera los datos de la demo de GymTrack. Semilla fija: siempre salen los mismos.

    python gymtrack-backend/datos-demo/generar_datos.py

Simula día por día siete meses de un gimnasio inventado con las mismas reglas que aplica el sistema (renovaciones,
pases, caja con fondo, reservas, pedidos de rutina, tareas para no perder socios), así los números cierran entre sí.
Al final controla esa coherencia y, si algo no cierra, corta sin escribir nada.

Salida: siete juegos en src/main/resources/demo (datos-1 = hoy es lunes … datos-7 = hoy es domingo). El servidor usa
el del día de la semana en que arranca y corre las fechas semanas enteras: así las clases del lunes siguen cayendo
lunes y el gimnasio siempre aparece cerrado los domingos.
Las personas, los teléfonos y los mails son inventados. No hay contraseñas: a la demo se entra por rol.
"""
import gzip, json, os, random, string, sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta

sys.stdout.reconfigure(encoding='utf-8')
AQUI = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(AQUI, '..', 'src', 'main', 'resources', 'demo')
SEMILLA = 20261221
LUNES_BASE = date(2026, 12, 14)
DIAS = 214
FONDO = 15000
CAT = json.load(open(os.path.join(AQUI, 'catalogo.json'), encoding='utf-8'))
UN = timedelta(days=1)

PLANES = {  # tipo: (precio viejo, precio actual, días, pases)
    'MENSUAL': (25000, 28000, 30, None), 'OCHO_PASES': (18000, 20000, 30, 8), 'DOCE_PASES': (21500, 24000, 30, 12),
    'TRIMESTRAL': (67000, 75000, 90, None), 'SEMESTRAL': (126000, 140000, 180, None), 'ANUAL': (235000, 260000, 365, None)}
NOMBRE_PLAN = {'MENSUAL': 'Pase libre mensual', 'OCHO_PASES': '8 pases', 'DOCE_PASES': '12 pases',
               'TRIMESTRAL': 'Trimestral', 'SEMESTRAL': 'Semestral', 'ANUAL': 'Anual'}
INCLUYE = {'MENSUAL': 'Sala de musculación y clases grupales, todos los días', 'TRIMESTRAL': 'Pase libre por 90 días', 'SEMESTRAL': 'Pase libre por 180 días',
           'ANUAL': 'Pase libre por un año', 'OCHO_PASES': 'Dos veces por semana', 'DOCE_PASES': 'Tres veces por semana'}
NOMBRES_F = ['Abril', 'Agustina', 'Ana', 'Belén', 'Camila', 'Carolina', 'Delfina', 'Emilia', 'Florencia', 'Guadalupe', 'Jazmín', 'Josefina',
             'Juana', 'Lara', 'Lorena', 'Mariana', 'Martina', 'Micaela', 'Milagros', 'Natalia', 'Paula', 'Pilar', 'Rocío', 'Silvina', 'Valentina', 'Victoria']
NOMBRES_M = ['Agustín', 'Bautista', 'Bruno', 'Cristian', 'Diego', 'Emiliano', 'Ezequiel', 'Facundo', 'Federico', 'Franco', 'Gabriel', 'Gonzalo',
             'Ignacio', 'Joaquín', 'Lautaro', 'Leandro', 'Lucas', 'Marcos', 'Mateo', 'Nicolás', 'Pablo', 'Ramiro', 'Santiago', 'Tomás', 'Walter']
APELLIDOS = ['Acosta', 'Aguirre', 'Altamirano', 'Benítez', 'Bustos', 'Cabrera', 'Carrizo', 'Castro', 'Córdoba', 'Díaz', 'Domínguez', 'Farías',
             'Fernández', 'Ferreyra', 'García', 'Giménez', 'Godoy', 'Herrera', 'Juárez', 'Ledesma', 'López', 'Luna', 'Maldonado', 'Medina',
             'Molina', 'Morales', 'Moreno', 'Navarro', 'Ojeda', 'Olmos', 'Ortiz', 'Páez', 'Peralta', 'Pereyra', 'Ponce', 'Quiroga', 'Ramírez',
             'Ríos', 'Rivero', 'Rojas', 'Romero', 'Sosa', 'Suárez', 'Toledo', 'Torres', 'Vega', 'Villalba', 'Zárate']
DIA_SQL = ['LUNES', 'MARTES', 'MIÉRCOLES', 'JUEVES', 'VIERNES', 'SÁBADO', 'DOMINGO']
MOTIVOS = {'PRECIO': 'Se le complicó pagar este mes', 'FALTA_TIEMPO': 'Cambió de trabajo y no llega', 'MUDANZA': 'Se mudó de barrio',
           'HORARIOS': 'Necesita más tarde los sábados', 'SALUD': 'El médico le pidió reposo', 'SIN_RESULTADOS': 'Esperaba ver cambios más rápido',
           'OTRO_GIMNASIO': 'Le queda más cerca otro'}


def sql(v):
    if v is None: return 'NULL'
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, datetime): return "'" + v.strftime('%Y-%m-%d %H:%M:%S') + "'"
    if isinstance(v, (date, time)): return "'" + v.isoformat() + "'"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def sin_acentos(t): return t.lower().translate(str.maketrans('áéíóúñü', 'aeiounu')).replace(' ', '')


def pesos(p): return f'$ {p:,}'.replace(',', '.') + ',00'


class Gimnasio:
    def __init__(self, hoy):
        self.hoy, self.r, self.t = hoy, random.Random(SEMILLA), defaultdict(list)
        self.inicio = hoy - timedelta(days=DIAS)
        self.suba = hoy - timedelta(days=88)          # ese día subieron los precios
        self.socios, self.asis, self.aud = [], [], []
        self.caja = defaultdict(lambda: {'EFECTIVO': 0, 'TARJETA': 0, 'TRANSFERENCIA': 0, 'n': 0})
        self.dias_socio, self.ausentes = defaultdict(set), defaultdict(set)

    def fila(self, tabla, **c):
        self.t[tabla].append(c); return c

    def nueva(self, tabla, **c):
        return self.fila(tabla, id=len(self.t[tabla]) + 1, **c)

    def abierto(self, d): return d.weekday() != 6

    def habil(self, d):
        while not self.abierto(d): d -= UN
        return d

    def atras(self, n): return self.habil(self.hoy - timedelta(days=n))

    def h(self, d, hora, desvio=0):
        """Momento del día `d`; si es hoy, nunca más tarde que las 9:40 (el resto del día todavía no pasó)"""
        m = int(hora * 60 + (self.r.gauss(0, desvio) if desvio else 0))
        if d == self.hoy: m = min(m, 9 * 60 + 40)
        m = max(6 * 60 + 35, min(21 * 60 + 50, m))
        return datetime.combine(d, time(m // 60, m % 60, self.r.randrange(60)))

    def auditar(self, cuando, accion, recurso, usuario='carla', rol='ADMIN', socio=None, detalle=None):
        if (self.hoy - cuando.date()).days <= 45:
            self.aud.append(dict(fecha=cuando, accion=accion, recurso=recurso, usuario=usuario, rol=rol, ip='192.0.2.10', detalle=detalle,
                                 socio_id=socio['id'] if socio else None, socio_nombre=f"{socio['nombre']} {socio['apellido']}" if socio else None))

    # ── Socios, membresías, pagos e ingresos ─────────────────────────────────
    def socio(self, nombre, apellido, genero, alta, plan, dias_semana, hora, **kw):
        i = len(self.socios) + 1
        s = dict(id=i, nombre=nombre, apellido=apellido, dni=str(30100000 + (i - 1) * 7919), genero=genero, alta=alta, plan=plan,
                 ritmo=dias_semana, hora=hora, nac=date(self.r.randint(1968, 2007), self.r.randint(1, 12), self.r.randint(1, 28)),
                 medio=self.r.choices(['EFECTIVO', 'TRANSFERENCIA', 'TARJETA'], [46, 40, 14])[0], puntual=self.r.random(),
                 mem=None, activo=True, baja=None, deja=None)
        s.update(kw); self.socios.append(s); return s

    def precio(self, plan, d): return PLANES[plan][1 if d >= self.suba else 0]

    def cobrar(self, s, cuando, medio=None, obs=None):
        """Igual que MembresiaService.renovar: si está vigente suma días, si no arranca hoy"""
        plan, d, m = s['plan'], cuando.date(), s['mem']
        _, _, dias, pases = PLANES[plan]
        if m and m['vence'] >= d and m['estado'] == 'ACTIVA': m['vence'] += timedelta(days=dias)
        else:
            if not m: m = s['mem'] = dict(id=sum(1 for x in self.socios if x['mem']) + 1, creada=cuando)
            m['inicio'], m['vence'] = d, d + timedelta(days=dias)
        m.update(plan=plan, precio=self.precio(plan, d), pases=pases, estado='ACTIVA')
        medio = medio or (s['medio'] if self.r.random() < .85 else self.r.choice(['EFECTIVO', 'TRANSFERENCIA']))
        self.t['pagos'].append(dict(mem=m['id'], monto=m['precio'], metodo_pago=medio, estado_pago='COMPLETADO', fecha_pago=cuando, observaciones=obs, tipo_plan=plan))
        c = self.caja[d]; c[medio] += m['precio']; c['n'] += 1
        self.auditar(cuando, 'Cobró un plan', 'POST /api/v1/pagos/con-membresia', socio=s, detalle=f"{plan} · ${m['precio']}.00 · {medio} · vence {m['vence']}")

    def ciclo(self, m, d):
        def mas(k):
            a, b = divmod(m['inicio'].month - 1 + k, 12); y, mes = m['inicio'].year + a, b + 1
            ult = (date(y + mes // 12, mes % 12 + 1, 1) - UN).day
            return date(y, mes, min(m['inicio'].day, ult))
        k = 0
        while mas(k + 1) <= d: k += 1
        return mas(k), min(mas(k + 1) - UN, m['vence'])

    def usados(self, s, d):
        a, b = self.ciclo(s['mem'], d)
        return sum(a <= x <= b for x in self.dias_socio[s['id']]) + sum(a <= x <= b for x in self.ausentes[s['id']])

    def entrar(self, s, cuando):
        """Igual que AsistenciaService.registrarCheckin"""
        d, m, obs, ok = cuando.date(), s['mem'], None, False
        if m['vence'] < d or m['estado'] != 'ACTIVA': obs = 'Acceso denegado: membresía vencida. Debe renovar para ingresar.'
        else:
            ya = d in self.dias_socio[s['id']]; quedan = None if not m['pases'] else m['pases'] - self.usados(s, d)
            if quedan is not None and quedan <= 0 and not ya:
                obs = f"Acceso denegado: usó los {m['pases']} pases del mes. Se renuevan el {self.ciclo(m, d)[1] + UN}."
            else:
                ok = True; falta = (m['vence'] - d).days
                if ya: obs = 'Ya había ingresado hoy (no consume otro pase).'
                elif quedan is not None and quedan - 1 <= 2: obs = 'Último pase del mes.' if quedan == 1 else f'Le quedan {quedan - 1} pases este mes.'
                if falta <= 5:
                    aviso = 'La membresía vence hoy.' if falta == 0 else f'La membresía vence en {falta} días.'
                    obs = f'{obs} {aviso}' if obs else aviso
                self.dias_socio[s['id']].add(d)
        self.asis.append(dict(fecha=d, hora=cuando.time(), observacion=obs, permitido=ok, tipo='ENTRADA', socio_id=s['id'], _t=cuando))

    def vivir(self, s, d):
        """Un día en la vida de un socio: viene o no, y paga cuando le toca"""
        if not s['activo'] or d < s['alta'] or not self.abierto(d): return
        m = s['mem']
        if not m:
            if s.get('sin_plan'): return
            t = self.h(d, s['hora'] - .4, 10); self.cobrar(s, t, obs='Alta')
            if not s.get('nunca_vino'): self.entrar(s, t + timedelta(minutes=6))
            return
        if s.get('nunca_vino'): return
        falta = (m['vence'] - d).days
        if s['deja'] and d >= s['deja']:
            if falta < -9 and (d - s['deja']).days > 6: self.baja(s, d)
            return
        if s.get('corte') and d > s['corte']: return                       # dejó de venir (caso para mostrar)
        viene = self.r.random() < s['ritmo'] / 6 * (.55 if d.weekday() == 5 else 1.09)
        if d == self.hoy: viene = viene and s['hora'] < 9.6 and not s.get('no_hoy')
        t = self.h(d, s['hora'] + self.r.choice([0, 0, 0, .5, -.5]), 14)
        puede = not (s.get('no_paga_desde') and d >= s['no_paga_desde'])
        if puede and 0 <= falta <= 4 and viene and s['puntual'] > .45: self.cobrar(s, t - timedelta(minutes=4))
        elif falta < 0:
            if not puede:
                if viene and falta >= -2: self.entrar(s, t)
                return
            if viene:
                if self.r.random() < .4: self.entrar(s, t)                 # primero lo frena el sistema…
                self.cobrar(s, t + timedelta(minutes=5)); t += timedelta(minutes=8)   # …y renueva
        if viene:
            if m['pases'] and m['vence'] >= d and self.usados(s, d) >= m['pases'] and self.r.random() > .25: return
            self.entrar(s, t)

    def baja(self, s, d):
        mot = self.r.choices(list(MOTIVOS), [5, 5, 3, 2, 2, 1, 1])[0]
        t = self.h(d, 11, 40); s['activo'], s['baja'] = False, t
        self.nueva('bajas_socios', socio_id=s['id'], socio_nombre=f"{s['nombre']} {s['apellido']}", fecha=t, motivo=mot, detalle=MOTIVOS[mot], registrado_por='carla')
        self.auditar(t, 'Dio de baja al socio', f"PUT /api/v1/socios/{s['id']}/baja", socio=s, detalle=f'Motivo: {mot}')

    def armar_socios(self):
        H, D, g, r = self.hoy, self.atras, self.socio, self.r
        # Los primeros socios son los casos para mostrar en vivo (ver docs/presentacion/Guion_Demo.md)
        self.sofia = g('Sofía', 'Martínez', 'FEMENINO', D(200), 'MENSUAL', 3.6, 18.5, vence=3)
        self.diego = g('Diego', 'Ramírez', 'MASCULINO', D(150), 'MENSUAL', 3.4, 19, vence=-2)
        self.valentina = g('Valentina', 'López', 'FEMENINO', D(120), 'OCHO_PASES', 2.2, 17.5, usa=8)
        self.mateo = g('Mateo', 'Fernández', 'MASCULINO', D(135), 'DOCE_PASES', 3, 20, usa=10)
        self.martina = g('Martina', 'Castro', 'FEMENINO', D(100), 'MENSUAL', 3.2, 18, vence=0)
        self.franco = g('Franco', 'Díaz', 'MASCULINO', D(110), 'MENSUAL', 2.5, 19.5, no_hoy=True)
        self.camila = g('Camila', 'Sosa', 'FEMENINO', D(170), 'MENSUAL', 2, 10, deja=D(68))
        self.bruno = g('Bruno', 'Pereyra', 'MASCULINO', D(1), 'MENSUAL', 3, 19, sin_plan=True)
        self.lucas = g('Lucas', 'Herrera', 'MASCULINO', D(18), 'MENSUAL', 3.6, 19, no_hoy=True)
        self.ana = g('Ana', 'Giménez', 'FEMENINO', D(95), 'DOCE_PASES', 2.6, 9, puntual=.9)
        self.ignacio = g('Ignacio', 'Vega', 'MASCULINO', D(140), 'TRIMESTRAL', 3, 20, corte=D(15))
        self.rocio = g('Rocío', 'Luna', 'FEMENINO', D(5), 'MENSUAL', 3, 18, nunca_vino=True)
        usados = {(s['nombre'], s['apellido']) for s in self.socios}
        for i in range(74):
            while True:
                fem = r.random() < .52
                n, a = r.choice(NOMBRES_F if fem else NOMBRES_M), r.choice(APELLIDOS)
                if (n, a) not in usados: usados.add((n, a)); break
            # 34 ya venían cuando arrancó el sistema; el resto se fue sumando
            alta = self.inicio + timedelta(days=r.randint(0, 9)) if i < 34 else H - timedelta(days=int(r.triangular(3, DIAS - 12, 60)))
            while not self.abierto(alta): alta += UN
            plan = r.choices(list(PLANES), [44, 17, 17, 14, 5, 3])[0]
            ritmo = {'OCHO_PASES': 1.9, 'DOCE_PASES': 2.7}.get(plan) or r.uniform(1.8, 4.6)
            hora = r.choices([7, 8, 9, 10.5, 15, 17, 18, 19, 20], [9, 10, 8, 6, 4, 13, 20, 19, 11])[0]
            deja = alta + timedelta(days=int(r.uniform(35, 170))) if r.random() < .27 else None
            if deja and deja > H - timedelta(days=12): deja = None
            s = g(n, a, 'FEMENINO' if fem else 'MASCULINO', alta, plan, ritmo, hora, deja=deja)
            if i in (40, 47, 55): s['no_paga_desde'] = H - timedelta(days=9 + i % 5)
            if i in (36, 52): s['corte'] = D(13 + i % 7)

    def simular(self):
        self.armar_socios()
        # Casos con fecha justa: se eligen los días de pago para que la cuota o los pases caigan donde hace falta
        pagos_de = {}
        for s in self.socios:
            if 'vence' in s:
                x = self.hoy + timedelta(days=s['vence'] - 30); ps = []
                while x > s['alta'] - timedelta(days=3): ps.append(x); x -= timedelta(days=30)
                s['alta'] = ps[-1]; pagos_de[s['id']] = set(ps)
            if 'usa' in s:
                x = self.atras(24); ps = [x]
                while x - timedelta(days=31) > s['alta']: x = self.habil(x - timedelta(days=31)); ps.append(x)
                s['alta'] = ps[-1]; pagos_de[s['id']] = set(ps)
                pos = [d for d in (ps[0] + timedelta(days=k) for k in range(24)) if self.abierto(d) and d < self.hoy]
                s['agenda'] = {pos[round(k * (len(pos) - 1) / (s['usa'] - 1))] for k in range(s['usa'])}
        for n in range(DIAS + 1):
            d = self.inicio + timedelta(days=n)
            for s in self.socios:
                pag = pagos_de.get(s['id'])
                if pag is None: self.vivir(s, d); continue
                if d < s['alta']: continue
                if d in pag:                                               # un domingo solo puede ser una transferencia
                    t = self.h(d, s['hora'] - .3, 4) if self.abierto(d) else self.h(d, 12)
                    self.cobrar(s, t, medio=None if self.abierto(d) else 'TRANSFERENCIA', obs='Alta' if d == s['alta'] else None)
                if not self.abierto(d) or d == self.hoy: continue
                m = s['mem']
                if 'agenda' in s and d >= max(pag): viene = d in s['agenda']
                elif s is self.sofia: viene = d.weekday() in (0, 2, 4) or (d.weekday() == 5 and self.r.random() < .3)
                else: viene = self.r.random() < s['ritmo'] / 6 and not (m['pases'] and self.usados(s, d) >= m['pases'])
                if s is self.diego and m['vence'] < d: viene = d == self.atras(1)
                if viene: self.entrar(s, self.h(d, s['hora'] + .15, 6))
        # Franco pidió cancelar la membresía hace una semana
        f = self.franco; t = self.h(self.atras(8), 12)
        self.asis = [a for a in self.asis if a['socio_id'] != f['id'] or a['_t'] < t]
        self.dias_socio[f['id']] = {a['fecha'] for a in self.asis if a['socio_id'] == f['id'] and a['permitido']}
        f['mem']['estado'] = 'CANCELADA'
        self.auditar(t, 'Cambió el estado de una membresía', f"PATCH /api/v1/membresias/{f['mem']['id']}/estado", socio=f, detalle=f"Canceló la membresía {f['mem']['plan']}")

    # ── Caja ──────────────────────────────────────────────────────────────────
    def armar_caja(self):
        r, fondo = self.r, FONDO
        gastos = [('SUMINISTROS', 'Bidones de agua', 5200), ('SUMINISTROS', 'Papel y toallas descartables', 6800), ('LIMPIEZA', 'Artículos de limpieza', 9400),
                  ('VARIOS', 'Café y yerba para recepción', 5900), ('REPARACION', 'Lámpara del vestuario', 7900), ('VARIOS', 'Fotocopias y cartelería', 3600),
                  ('LIMPIEZA', 'Alcohol y paños para las máquinas', 4800), ('REPARACION', 'Herrajes de la puerta', 10800)]
        self.mant = [(self.atras(n), maq, desc, costo, cat, tec) for n, maq, desc, costo, cat, tec in [
            (176, 12, 'Lubricación de la banda y ajuste del motor', 18000, 'PREVENTIVO', 'Service Fitness'), (131, 4, 'Cambio del cable de acero', 32000, 'CORRECTIVO', 'Service Fitness'),
            (95, 11, 'Ajuste de pedales y resistencia', 9000, 'PREVENTIVO', 'Service Fitness'), (61, 5, 'Cambio de la polea inferior', 15000, 'CORRECTIVO', 'Taller del barrio'),
            (33, 1, 'Engrase de guías y control de topes', 12000, 'PREVENTIVO', 'Service Fitness'), (12, 9, 'Cambio de rulemanes', 21000, 'CORRECTIVO', 'Taller del barrio')]]
        ayer = self.sin_cerrar = self.atras(1)         # la caja del último día abierto quedó sin cerrar
        for n in range(DIAS + 1):
            d = self.inicio + timedelta(days=n); c, egr = self.caja[d], []
            if self.abierto(d):
                hay = fondo + c['EFECTIVO']
                for f, _, desc, costo, _, _ in self.mant:
                    if f == d and hay > costo: egr.append(('REPARACION', desc, costo)); hay -= costo
                if d == self.hoy or d == ayer: egr.append(gastos[0] if d == self.hoy else gastos[3])
                elif r.random() < .3:
                    g = r.choice(gastos)
                    if hay > g[2] + 4000: egr.append(g)
            for cat, desc, monto in egr:
                t = self.h(d, r.uniform(9, 18) if d != self.hoy else 9.2)
                self.nueva('egresos', categoria=cat, created_at=t, descripcion=desc, fecha=d, monto=monto, registrado_por='carla')
                self.auditar(t, 'Registró un egreso de caja', 'POST /api/v1/egresos', detalle=f'{desc} · ${monto}.00')
            if d < ayer and (self.abierto(d) or c['n']):
                tot = sum(x[2] for x in egr); esperado = fondo + c['EFECTIVO'] - tot
                dif = r.choices([0, -500, -200, 300, 1000, -1000], [78, 6, 6, 4, 3, 3])[0] if self.abierto(d) else 0
                contado = esperado + dif; deja = min(contado, FONDO)
                t = datetime.combine(d, time(21 if d.weekday() < 5 else 14, r.randint(2, 25)))
                self.nueva('cierre_caja', balance_calculado=esperado, cantidad_pagos=c['n'], creado_por='carla', created_at=t, diferencia=dif, fecha=d, monto_contado=contado,
                           observaciones=None if not dif else ('Faltó cambio chico' if dif < 0 else 'Sobró un vuelto'), total_efectivo=c['EFECTIVO'], total_egresos=tot,
                           total_tarjeta=c['TARJETA'], total_transferencia=c['TRANSFERENCIA'], fondo_inicial=fondo, deja_en_caja=deja)
                self.auditar(t, 'Cerró la caja', 'POST /api/v1/cierre-caja', detalle=f'Esperado ${esperado} · contado ${contado}')
                fondo = deja

    # ── Clases ────────────────────────────────────────────────────────────────
    def armar_clases(self):
        r, H = self.r, self.hoy
        clases = [('Spinning', 8, 'Bicicletas fijas con música, a ritmo.', 1, 3, [(d, '19:00', '19:50') for d in range(5)]),
                  ('Funcional', 12, 'Circuitos con el peso del cuerpo y kettlebells.', 3, 2, [(1, '08:00', '09:00'), (1, '18:00', '19:00'), (3, '08:00', '09:00'), (3, '18:00', '19:00')]),
                  ('Yoga', 10, 'Movilidad, respiración y fuerza suave.', 5, 3, [(0, '10:00', '11:00'), (2, '10:00', '11:00'), (4, '10:00', '11:00')]),
                  ('Boxeo recreativo', 10, 'Técnica y cardio, sin contacto.', 7, 2, [(0, '20:00', '21:00'), (2, '20:00', '21:00'), (5, '10:00', '11:00')]),
                  ('Stretching', None, 'Elongación guiada. En pausa hasta que vuelva la profe.', 4, 3, [(5, '12:00', '13:00')])]
        vig = [s for s in self.socios if s['id'] > 12 and s['activo'] and s['mem'] and s['mem']['vence'] >= H + timedelta(days=7) and not s['mem']['pases'] and not s.get('corte')]
        self.reservas = []
        for i, (nom, cupo, desc, color, prof, hs) in enumerate(clases, 1):
            self.nueva('disciplinas', activa=nom != 'Stretching', cupo_maximo=cupo, descripcion=desc, horario=None, instructor=None, nombre=nom, hora_fin=None, hora_inicio=None, color=color, profesor_id=prof)
            for wd, a, b in hs: self.nueva('disciplina_horarios', disciplina_id=i, dia=DIA_SQL[wd], hora_inicio=a, hora_fin=b)
            if nom == 'Stretching': continue
            fijos = r.sample(vig, {'Spinning': 5, 'Funcional': 7, 'Yoga': 5, 'Boxeo recreativo': 4}[nom])
            for s in sorted(fijos, key=lambda s: s['id']):
                self.nueva('disciplina_inscripciones', disciplina_id=i, socio_id=s['id'], fecha_alta=max(s['alta'], H - timedelta(days=r.randint(15, 120))))
            ids = {s['id'] for s in fijos}
            # Historia: quien reservó y vino → ASISTIO; si no vino → AUSENTE (solo planes libres: en los demás gasta un pase)
            for n in range(60, 0, -1):
                d = H - timedelta(days=n)
                for wd, a, _ in hs:
                    if d.weekday() != wd: continue
                    hora, n_clase = int(a[:2]), 0
                    entradas = {x['socio_id'] for x in self.asis if x['fecha'] == d and x['permitido'] and abs(x['hora'].hour - hora) <= 1}
                    for sid in sorted(entradas - ids):
                        if n_clase < cupo - len(ids) and r.random() < .45: self.reservar(i, sid, d, a, 'ASISTIO'); n_clase += 1
                    s = r.choice(vig)
                    if s['id'] not in ids and s['alta'] < d - timedelta(days=4) and d not in self.dias_socio[s['id']] and r.random() < .3:
                        est = r.choice(['AUSENTE', 'CANCELADA', 'CANCELADA']); self.reservar(i, s['id'], d, a, est)
                        if est == 'AUSENTE': self.ausentes[s['id']].add(d)
            # Próximos 7 días. Spinning siempre completa y con lista de espera: es el caso para mostrar
            for n in range(0, 7):
                d = H + timedelta(days=n)
                for wd, a, _ in hs:
                    if d.weekday() != wd or (n == 0 and int(a[:2]) < 18): continue
                    toma = (cupo - len(ids)) if nom == 'Spinning' else r.randint(1, 3)
                    ele = r.sample([s for s in vig if s['id'] not in ids], toma + (2 if nom == 'Spinning' else 0))
                    for k, s in enumerate(ele): self.reservar(i, s['id'], d, a, 'CONFIRMADA' if k < toma else 'ESPERA', k)
                    if nom == 'Funcional' and n > 2: self.reservar(i, fijos[0]['id'], d, a, 'LIBERADA')
        for k, x in enumerate(sorted(self.reservas, key=lambda x: x['creada']), 1): self.fila('reservas_clase', id=k, **x)

    def reservar(self, disc, sid, d, hora, estado, orden=0):
        creada = self.h(self.habil(min(d, self.hoy) - timedelta(days=2 if d >= self.hoy else self.r.randint(1, 3))), 9 + orden if d >= self.hoy else self.r.uniform(9, 20))
        fin = creada + timedelta(hours=3) if estado == 'CANCELADA' else datetime.combine(d, time(int(hora[:2]) + 1, 30)) if estado in ('ASISTIO', 'AUSENTE') else creada
        self.reservas.append(dict(disciplina_id=disc, socio_id=sid, fecha=d, hora_inicio=hora, estado=estado, creada=creada, actualizada=fin))

    # ── Rutinas, entrenamientos y pedidos ─────────────────────────────────────
    def rutina(self, origen, nombre, desc, socio, cuando, notas=None, plantilla=None, factor=1.0):
        base = CAT['rutinas'][origen - 1]
        x = self.nueva('rutinas', nombre=nombre, descripcion=desc, socio_id=socio, fecha_creacion=cuando, dificultad=base[5], objetivo=base[6], notas_profe=notas,
                       fecha_renovacion=cuando, visible_socios=True, elegida_por_socio=False, plantilla_origen_id=plantilla)
        self.ej_de[x['id']] = []
        for e in CAT['rutina_ejercicios']:
            if e[1] != origen: continue
            peso = None if e[5] is None else max(2.5, round(e[5] * factor / 2.5) * 2.5)
            self.ej_de[x['id']].append(self.nueva('rutina_ejercicios', rutina_id=x['id'], nombre_ejercicio=e[2], series=e[3], repeticiones=e[4], peso_kg=peso, orden=e[6], notas=e[7],
                                                  descanso_seg=e[8], ejercicio_catalogo_id=e[9], es_calentamiento=e[10], dia=e[11], superserie=e[12]))
        for q in ['Lunes', 'Miércoles', 'Viernes'] if origen == 5 else [b for a, b in CAT['rutina_dias'] if a == origen]: self.fila('rutina_dias', rutina_id=x['id'], dia=q)
        for a, b in CAT['rutina_trenes']:
            if a == origen: self.fila('rutina_trenes', rutina_id=x['id'], tren=b)
        return x

    def armar_rutinas(self):
        r, H = self.r, self.hoy; self.ej_de = {}
        ini = datetime.combine(self.habil(self.inicio + timedelta(days=2)), time(10, 15))
        for k in range(1, 5): self.rutina(k, CAT['rutinas'][k - 1][1], CAT['rutinas'][k - 1][2], None, ini + timedelta(minutes=25 * k))
        t = self.h(self.atras(50), 18.8)
        r_sofia = self.rutina(5, 'Torso y piernas — Sofía', 'Armada para Sofía: más glúteos y espalda.', 1, t, 'Cuidá la espalda baja en el peso muerto: barra pegada a las piernas.')
        activos = [s for s in self.socios if s['activo'] and s['mem'] and s['mem']['estado'] == 'ACTIVA' and not s.get('nunca_vino')]
        propias = r.sample([s for s in activos if s['id'] > 12 and (H - s['alta']).days > 65], 12)
        self.rutina_de = {1: (r_sofia, t)}
        for k, s in enumerate(propias):
            o = 1 + k % 4; c = self.h(self.atras([10, 18, 25, 31, 38, 47, 60][k % 7]), r.uniform(9, 19))
            x = self.rutina(o, f"{CAT['rutinas'][o - 1][1]} — {s['nombre']}"[:50], f"Adaptada para {s['nombre']}.", s['id'], c, plantilla=o, factor=.8 if s['genero'] == 'FEMENINO' else 1.2)
            self.rutina_de[s['id']] = (x, c)
            self.auditar(c, 'Copió y ajustó una plantilla para un socio', f'POST /api/v1/rutinas/{o}/personalizar', 'martin.demo', 'PROFESOR', s, x['nombre'])
        for s in activos:
            if s['id'] in self.rutina_de or s is self.lucas or (s['id'] > 12 and r.random() < .06): continue
            d = self.atras(r.choice([6, 12, 20, 27, 33, 39, 46, 55])); d = max(d, s['alta'])
            c = self.h(d, r.uniform(9, 19)); o = r.randint(1, 4)
            self.nueva('rutina_asignaciones', rutina_id=o, socio_id=s['id'], fecha_asignacion=c, asignada_por='martin.demo' if r.random() < .8 else 'lucia.demo', elegida_por_socio=False)
            self.rutina_de[s['id']] = (self.t['rutinas'][o - 1], c)
            self.auditar(c, 'Asignó una plantilla de rutina', f'POST /api/v1/rutinas/{o}/asignar', 'martin.demo', 'PROFESOR', s, CAT['rutinas'][o - 1][1])
        self.entrenamientos(activos)
        self.pedidos(propias)

    def entrenamientos(self, activos):
        """Solo en días en los que el socio realmente vino"""
        r, H, ses = self.r, self.hoy, []
        com = ['¡Hoy salió todo! Subí de peso en la prensa.', 'Me costó la última serie, ¿bajamos un poco el peso?', 'Me quedó corto el descanso.', 'Sentí un tironcito en el hombro, aflojé.', 'Muy buena la rutina nueva.']
        for s in [self.sofia] + r.sample([s for s in activos if s['id'] in self.rutina_de and s['id'] != 1], 22):
            x, desde = self.rutina_de[s['id']]; por_dia = defaultdict(list)
            for e in self.ej_de[x['id']]:
                if not e['es_calentamiento']: por_dia[e['dia']].append(e)
            mejor, k, f0 = {}, 0, 1 if s is self.sofia else .72 if s['genero'] == 'FEMENINO' else 1
            for d in sorted(y for y in self.dias_socio[s['id']] if y > desde.date()):
                if s is not self.sofia and r.random() < .35: continue
                dia = sorted(por_dia)[k % len(por_dia)]; vuelta = k // len(por_dia); k += 1
                hora = max(a['_t'] for a in self.asis if a['socio_id'] == s['id'] and a['fecha'] == d and a['permitido'])
                dura = r.randint(44, 68); fin = hora + timedelta(minutes=dura)
                if fin > datetime.combine(H, time(9, 50)): continue          # todavía está entrenando
                vol = rec = sers = 0
                for e in por_dia[dia]:
                    sers += e['series']
                    if e['peso_kg'] is None: continue
                    peso = max(2.5, round(e['peso_kg'] * f0 * (.86 + .035 * vuelta + r.uniform(-.02, .02)) / 2.5) * 2.5)
                    reps = max(4, e['repeticiones'] + r.choice([0, 0, 0, -1, 1])); vol += peso * reps * e['series']; n = e['nombre_ejercicio']
                    if n in mejor and peso > mejor[n]: rec += 1
                    mejor[n] = max(peso, mejor.get(n, 0))
                    self.nueva('progreso_ejercicio', created_at=fin, fecha=d, observacion=None, peso_kg=peso, repeticiones_reales=reps, series_realizadas=e['series'], rutina_ejercicio_id=e['id'], socio_id=s['id'], rpe=r.choice([7, 7, 8, 8, 9]))
                nuevo = (H - d).days <= 3
                ses.append(dict(socio_id=s['id'], rutina_id=x['id'], rutina_nombre=x['nombre'], dia=dia, fecha=d, duracion_min=dura, series=sers, volumen_kg=vol, records=rec,
                                sensacion=r.choices(['MUY_FACIL', 'BIEN', 'DURO', 'MUY_DURO'], [1, 6, 4, 1])[0], comentario=r.choice(com) if r.random() < (.35 if nuevo else .1) else None, leida=not nuevo, creada=fin))
        for s in sorted(ses, key=lambda x: x['creada']): self.nueva('sesiones_entrenamiento', **s)

    def pedidos(self, propias):
        """Pedidos de rutina en todos sus estados: pendiente, en curso, hecha, descartada y cancelada"""
        H, filas = self.hoy, []
        textos = [('FUERZA', 3, 'Quiero mejorar los básicos.'), ('PERDIDA_GRASA', 4, 'Busco algo con más cardio.'), ('RESISTENCIA', 3, 'Estoy preparando una carrera de 10 km.'),
                  ('SALUD', 2, 'Tengo poco tiempo, dos veces por semana.'), ('HIPERTROFIA', 5, 'Puedo venir todos los días.')]
        lista = [(self.sofia, 'HIPERTROFIA', 3, 'Quiero trabajar más glúteos y espalda.', 'HECHA', 51),
                 (self.lucas, 'HIPERTROFIA', 4, 'Quiero ganar masa muscular. Puedo venir cuatro veces por semana, a la tarde.', 'PENDIENTE', 1),
                 (self.ana, 'SALUD', 3, 'Vuelvo de una lesión de rodilla, necesito algo suave.', 'EN_CURSO', 3)]
        for k, est in enumerate(['HECHA', 'HECHA', 'HECHA', 'HECHA', 'DESCARTADA', 'CANCELADA', 'PENDIENTE']):
            s = propias[k]; hace = (H - self.rutina_de[s['id']][1].date()).days + 1 if est == 'HECHA' else [9, 6, 0][k - 4]
            lista.append((s, *textos[k % 5], est, hace))
        for s, obj, dd, msj, est, hace in lista:
            c = self.h(self.atras(hace), 19.5 if hace else 8.5); tom = res = None; pid = None
            if est == 'HECHA':                                             # queda resuelto cuando se le arma la rutina
                rut, res = self.rutina_de[s['id']]; pid = rut['id']; c = min(c, res - timedelta(hours=3)); tom = res - timedelta(hours=1)
            elif est == 'EN_CURSO': tom = self.h(self.atras(1), 10.2)
            elif est != 'PENDIENTE': res = c + timedelta(hours=1, minutes=30)
            filas.append(dict(socio_id=s['id'], objetivo=obj, dias_semana=dd, mensaje=msj, estado=est, creada=c, tomada_por='martin.demo' if tom else None, tomada=tom, resuelta=res,
                              resuelta_por=None if not res else 'socio' if est == 'CANCELADA' else 'martin.demo', rutina_id=pid, motivo='Vení un día así te evaluamos antes de cambiarla.' if est == 'DESCARTADA' else None))
            self.auditar(c, 'Pidió una rutina a medida', 'POST /api/v1/socio-app/rutinas/pedido', s['dni'], 'SOCIO', s)
        for p in sorted(filas, key=lambda p: p['creada']):
            p = self.nueva('solicitudes_rutina', **p); s = self.socios[p['socio_id'] - 1]
            if p['tomada']: self.auditar(p['tomada'], 'Tomó un pedido de rutina', f"PATCH /api/v1/pedidos-rutina/{p['id']}/tomar", 'martin.demo', 'PROFESOR', s)
            if p['estado'] == 'DESCARTADA': self.auditar(p['resuelta'], 'Descartó un pedido de rutina', f"PATCH /api/v1/pedidos-rutina/{p['id']}/descartar", 'martin.demo', 'PROFESOR', s)

    # ── Fichas, máquinas, avisos, tareas, personal ────────────────────────────
    def armar_resto(self):
        r, H, t = self.r, self.hoy, self.t
        med = [('Molestia en la rodilla derecha', 'Evitar sentadilla profunda y saltos.'), ('Hernia lumbar operada en 2022', 'Sin peso muerto. Trabajar zona media.'), (None, 'Hipertensión controlada: medir esfuerzo, sin apneas.'), (None, None),
               ('Tendinitis en el hombro izquierdo', 'Press por encima de la cabeza con poco peso.'), (None, 'Asma leve: trae el inhalador.'), (None, None), ('Esguince de tobillo reciente', 'Sin impacto hasta el mes que viene.')]
        for k, s in enumerate([self.ana, self.sofia] + r.sample([s for s in self.socios if s['activo'] and s['id'] not in (1, self.ana['id'])], 34)):
            les, obs = med[0] if k == 0 else med[k % 8] if 2 <= k < 26 else (None, None)
            self.nueva('fichas_medicas', disponibilidad=r.choice(['Mañana', 'Tarde', 'Noche']), fecha_actualizacion=max(s['alta'], self.atras(r.randint(5, 150))),
                       historial_gimnasio=r.choice(['Primera vez en un gimnasio', 'Entrenó dos años', 'Vuelve después de un tiempo', 'Hizo deporte de chico']),
                       lesiones=les, nivel_aptitud=r.choice(['Principiante', 'Intermedio', 'Avanzado']), observaciones_medicas=obs, socio_id=s['id'])
        for tabla, cols in {'ejercicios_catalogo': ['id', 'activo', 'descripcion', 'es_maquina', 'nombre', 'imagen_url'], 'ejercicio_grupos': ['ejercicio_id', 'grupo'], 'ejercicio_maquinas_requeridas': ['ejercicio_id', 'maquina_id'],
                            'maquina_grupos': ['maquina_id', 'grupo'], 'maquinas': ['id', 'activa', 'ajustes', 'descripcion', 'instrucciones_uso', 'nombre', 'nro_maquina']}.items():
            for f in CAT[tabla]: self.fila(tabla, **dict(zip(cols, f)))
        self.fila('maquinas', id=13, activa=False, ajustes=None, descripcion='Fuera de servicio.', instrucciones_uso=None, nombre='Escaladora', nro_maquina='13')
        self.fila('maquina_grupos', maquina_id=13, grupo='Glúteos')
        for f, maq, desc, costo, cat, tec in self.mant:
            self.nueva('mantenimientos', costo=costo, descripcion=desc, fecha_creacion=self.h(f, 11), fecha_mantenimiento=f, observaciones=None, tecnico=tec, tipo='REALIZADO', maquina_id=maq, fecha_alta=f, telefono_tecnico='351 0009-0100', categoria=cat)
        for n, maq, desc, cat, f in [(4, 4, 'Engrase y control del cable de la polea alta', 'PREVENTIVO', H + timedelta(days=6)), (1, 12, 'La cinta hace ruido y se frena sola a los 10 minutos', 'CORRECTIVO', None)]:
            c = self.h(self.atras(n), 17)
            self.nueva('mantenimientos', costo=None, descripcion=desc, fecha_creacion=c, fecha_mantenimiento=f, observaciones=None, tecnico=None, tipo='PENDIENTE', maquina_id=maq, fecha_alta=c.date(), telefono_tecnico=None, categoria=cat)
            self.auditar(c, 'Reportó una falla o mantenimiento de máquina', 'POST /api/v1/mantenimientos', 'martin.demo', 'PROFESOR', None, desc)
        self.fila('configuracion_gimnasio', id=1, nombre='Gimnasio Demo', logo=None, color_acento=None, actualizado=datetime.combine(self.inicio, time(9)), semanas_rutina=6, recordatorio_activo=True, recordatorio_dias=3, recordatorio_mail=True, recordatorio_vencida=True)
        for p, (_, precio, dias, pases) in PLANES.items():
            self.fila('tarifas_membresia', tipo=p, descripcion=None, incluye=INCLUYE[p], precio=precio, duracion_dias=dias, nombre=NOMBRE_PLAN[p], pases_mensuales=pases, activo=True)
        self.fila('tarifas_membresia', tipo='VERANO', descripcion=None, incluye='Promo de la temporada pasada', precio=39000, duracion_dias=45, nombre='Promo verano', pases_mensuales=None, activo=False)
        # Usuarios: la clave guardada no corresponde a ninguna contraseña (a la demo se entra por rol)
        clave = lambda: '$2a$10$' + ''.join(r.choice(string.ascii_letters + string.digits) for _ in range(53))
        for k, (u, rol, n, a, esp, act) in enumerate([('carla', 'ADMIN', 'Carla', 'Ríos', None, True), ('martin.demo', 'PROFESOR', 'Martín', 'Olmos', 'Musculación', True),
                                                      ('lucia.demo', 'PROFESOR', 'Lucía', 'Paz', 'Clases grupales', True), ('ramiro.demo', 'PROFESOR', 'Ramiro', 'Soria', 'Funcional', False)], 1):
            self.nueva('usuarios', activo=act, email=f'{sin_acentos(n)}@demo.test', password=clave(), rol=rol, username=u, socio_id=None, apellido=a, especialidad=esp, nombre=n, telefono=f'351 0000-000{k}', pin_actualizado=None)
        for s in self.socios:
            if s in (self.bruno, self.rocio): continue                     # les falta generar el PIN
            self.nueva('usuarios', activo=s['activo'], email=None, password=clave(), rol='SOCIO', username=s['dni'], socio_id=s['id'], apellido=None, especialidad=None, nombre=None, telefono=None, pin_actualizado=datetime.combine(s['alta'], time(20)))
        self.nueva('dispositivos_kiosco', nombre='Tablet de recepción', creado=datetime.combine(self.atras(120), time(10)), creado_por='carla', activo=True, ultimo_uso=datetime.combine(H, time(7)))
        self.avisos()
        for n in range(13, -1, -1):
            f = datetime.combine(H - timedelta(days=n), time(4, 0, 7)); mal = n == 9
            self.nueva('backups', fecha=f, archivo=None if mal else f'gymtrack-backup-{f:%Y%m%d-%H%M%S}.zip', destino='LOCAL', tamano=None if mal else 418000 - n * 2100, tablas=None if mal else 33, filas=None if mal else 12400 - n * 61,
                       duracion_ms=None if mal else 2100 + n * 13, estado='ERROR' if mal else 'OK', error='No se pudo guardar la copia: tiempo de espera agotado' if mal else None, manual=False)

    def avisos(self):
        H, t, notif, rec = self.hoy, self.t, [], []

        def aviso(cuando, destino, tipo, titulo, mensaje, socio=None, disciplina=None, activa=True):
            notif.append(dict(activa=activa, destinatario=destino, fecha_creacion=cuando, mensaje=mensaje, tipo=tipo, titulo=titulo, socio_id=socio, disciplina_id=disciplina, por_email=False, por_whatsapp=False))
        for n, de, ti, tt, m, di in [(96, 'TODOS', 'INFO', 'Nuevos precios', 'Desde la semana que viene se actualizan los planes. Los que ya pagaron mantienen su valor.', None), (70, 'TODOS', 'INFO', 'Feriado', 'El lunes abrimos de 9 a 13. ¡Buen fin de semana!', None),
                                     (44, 'TODOS', 'CLASE', 'Más boxeo', 'Sumamos los sábados a las 10. Anotate desde la app en Clases.', None), (12, 'DISCIPLINA', 'CLASE', 'Yoga: traé tu mat', 'Si tenés mat propio, traelo: somos más.', 3),
                                     (6, 'TODOS', 'INFO', 'Agua fresca', 'Cambiamos el dispenser del salón. Traé tu botella.', None), (2, 'TODOS', 'INFO', 'Horario por feriado', 'El próximo feriado abrimos de 8 a 13.', None)]:
            c = self.h(self.atras(n), 12); aviso(c, de, ti, tt, m, disciplina=di, activa=n < 90)
            self.auditar(c, 'Envió una notificación', 'POST /api/v1/notificaciones', detalle=tt)
        al_socio = lambda s, c, ti, tt, m: aviso(c, 'SOCIO', ti, tt, m, socio=s['id'])
        for s in self.socios:                                              # recordatorios de cuota: 3 días antes y el día después de vencer
            m = s['mem']
            if not m or not s['activo'] or m['estado'] == 'CANCELADA' or not -3 <= (m['vence'] - H).days <= 3: continue
            antes = m['vence'] >= H; fecha = m['vence'].strftime('%d/%m'); c = datetime.combine(m['vence'] - timedelta(days=3) if antes else m['vence'] + UN, time(9, 15))
            plan, precio = NOMBRE_PLAN[m['plan']], pesos(PLANES[m['plan']][1])
            al_socio(s, c, 'CUOTA', 'Tu cuota vence en 3 días' if antes else 'Se venció tu cuota',
                     f"Hola {s['nombre']}: tu plan {plan} vence el {fecha}. Renovalo ({precio}) en recepción o por transferencia y seguí entrenando sin cortes." if antes else
                     f"Hola {s['nombre']}: tu plan {plan} venció el {fecha} y por ahora no podés ingresar. Renovalo ({precio}) en recepción o por transferencia y volvé a entrenar. ¡Te esperamos!")
            rec.append(dict(socio_id=s['id'], fecha_vencimiento=m['vence'], tipo='ANTES' if antes else 'VENCIDA', enviado=c, por_mail=False))
        for k, x in enumerate(sorted(rec, key=lambda x: x['enviado']), 1): self.fila('recordatorios_cuota', id=k, **x)
        for p in t['solicitudes_rutina']:
            s = self.socios[p['socio_id'] - 1]
            if p['estado'] == 'HECHA': al_socio(s, p['resuelta'], 'RUTINA', 'Tu rutina está lista', 'Tu profe ya te armó la rutina que pediste. Mirala en "Rutina".')
            if p['estado'] == 'DESCARTADA': al_socio(s, p['resuelta'], 'RUTINA', 'Sobre tu pedido de rutina', p['motivo'])
        self.tareas(al_socio)
        for k, n in enumerate(sorted(notif, key=lambda n: n['fecha_creacion']), 1): self.fila('notificaciones', id=k, **n)

    def tareas(self, al_socio):
        """Las mismas reglas que RetencionService.generar, más el historial ya resuelto"""
        H, r, acc = self.hoy, self.r, []

        def add(s, tipo, estado, msj, hace=0):
            c = datetime.combine(H - timedelta(days=hace), time(9, 0, 4)); res = c + timedelta(hours=r.randint(1, 30)) if estado in ('HECHA', 'DESCARTADA') else None
            acc.append(dict(socio_id=s['id'], tipo=tipo, estado=estado, mensaje=f"¡Hola {s['nombre']}! {msj}" if estado != 'AUTOMATICA' else msj, creada=c, resuelta=res, resuelta_por=None if not res else r.choice(['carla', 'martin.demo'])))
        for s in self.socios:
            m = s['mem']
            if not s['activo'] or not m or m['estado'] != 'ACTIVA' or m['vence'] < H: continue
            vino = sorted(self.dias_socio[s['id']]); desde = (H - s['alta']).days
            if 3 <= desde <= 6 and not vino: add(s, 'NUEVO_SIN_VENIR', 'PENDIENTE', '¿Cómo estás? Te esperamos para tu primer entrenamiento: avisanos qué horario te queda cómodo y te armamos la rutina')
            if 14 <= desde <= 16: add(s, 'SEGUIMIENTO_14', 'PENDIENTE', 'Ya van dos semanas desde que arrancaste. ¿Cómo te sentís con la rutina? Si querés ajustamos algo.')
            if 25 <= desde <= 30 and len(vino) < 4: add(s, 'POCAS_VISITAS', 'PENDIENTE', 'Vimos que este primer mes viniste poco. ¿Te podemos ayudar con horarios o con la rutina? La idea es que le encuentres el gusto.')
            if not vino: continue
            sin = (H - vino[-1]).days; rec = [d for d in vino if d >= H - timedelta(days=60)]
            fr = 7 if len(rec) < 2 else max(2, (rec[-1] - rec[0]).days / (len(rec) - 1))
            if len(vino) >= 3 and desde > 14:
                if max(5, round(fr * 2.5)) <= sin < 10:
                    msj = f'Hace {sin} días que no venís. ¡Tu rutina te espera! Volver es más fácil de lo que parece.'
                    add(s, 'AUSENCIA_AVISO', 'AUTOMATICA', 'Te extrañamos — ' + msj); al_socio(s, datetime.combine(H, time(9)), 'RETENCION', 'Te extrañamos', msj)
                if sin >= max(10, round(fr * 4)): add(s, 'AUSENCIA_LLAMAR', 'PENDIENTE', f'Hace {sin} días que no te vemos por el gimnasio. ¿Todo bien? Si necesitás cambiar horarios o la rutina, decinos y lo armamos.')
            if sin <= 14:
                if s['id'] not in self.rutina_de: add(s, 'SIN_RUTINA', 'PENDIENTE', 'Vimos que todavía no tenés una rutina armada en la app. Pasá por el salón y el profe te arma una a tu medida.')
                else:
                    sem = (H - self.rutina_de[s['id']][1].date()).days // 7
                    if sem >= 6: add(s, 'RUTINA_VIEJA', 'PENDIENTE', f'Hace {sem} semanas que hacés la misma rutina: es un buen momento para renovarla y seguir progresando. ¿Cuándo venís así la armamos?')
        con = {a['socio_id'] for a in acc}
        viejos = [s for s in self.socios if s['activo'] and s['id'] > 12 and s['id'] not in con and len(self.dias_socio[s['id']]) > 10]
        for k, s in enumerate(r.sample(viejos, min(14, len(viejos)))):
            est = 'DESCARTADA' if k == 5 else ['AUTOMATICA', 'HECHA'][k % 2]
            add(s, 'AUSENCIA_AVISO' if est == 'AUTOMATICA' else 'AUSENCIA_LLAMAR', est, 'Te extrañamos — Hace unos días que no venís. ¡Tu rutina te espera!' if est == 'AUTOMATICA' else 'Hace unos días que no te vemos por el gimnasio. ¿Todo bien?', 6 + k * 2)
        for b in self.t['bajas_socios']:
            dias = (H - b['fecha'].date()).days; s = self.socios[b['socio_id'] - 1]; msj = 'Te extrañamos en el gimnasio. Si querés volver, te esperamos con una rutina nueva.'
            for n in (30, 60, 90):
                if n <= dias <= n + 4: add(s, f'RECUPERO_{n}', 'PENDIENTE', msj)
            if dias > 34: add(s, 'RECUPERO_30', r.choice(['HECHA', 'HECHA', 'DESCARTADA']), msj, dias - 30)
        for k, a in enumerate(sorted(acc, key=lambda a: a['creada']), 1): self.fila('acciones_retencion', id=k, **a)

    def cerrar_tablas(self):
        t, H = self.t, self.hoy
        for s in self.socios:
            m = s['mem']; alta = datetime.combine(s['alta'], time(6, 40)) if s is not self.bruno else self.h(s['alta'], 20)
            self.fila('socios', id=s['id'], activo=s['activo'], apellido=s['apellido'], dni=s['dni'], email=f"{sin_acentos(s['nombre'])}.{sin_acentos(s['apellido'])}@demo.test", estado='ACTIVO' if s['activo'] else 'INACTIVO', fecha_inicio=s['alta'],
                      fecha_nacimiento=s['nac'], fecha_vencimiento=m['vence'] if m else None, nombre=s['nombre'], telefono=f"351 0{s['id']:03d}-{s['id'] * 37 % 10000:04d}", fecha_creacion=alta, fecha_modificacion=s['baja'] or alta, disciplina_id=None,
                      ranking_visible=s['id'] == 1 or self.r.random() < .6, genero=s['genero'])
            self.auditar(alta, 'Dio de alta un socio', 'POST /api/v1/socios/alta', socio=s)
            if m:
                est = 'CANCELADA' if m['estado'] == 'CANCELADA' else 'ACTIVA' if m['vence'] >= H else 'VENCIDA'
                self.fila('membresias', id=m['id'], socio_id=s['id'], tipo_membresia=m['plan'], estado_membresia=est, fecha_inicio=m['inicio'], fecha_vencimiento=m['vence'], precio=m['precio'], fecha_creacion=m['creada'], pases_mensuales=m['pases'])
        t['membresias'].sort(key=lambda x: x['id'])
        # Un cobro anulado y una transferencia sin acreditar: no suman en la caja ni en los reportes
        a, b = [p for p in t['pagos'] if 10 <= (H - p['fecha_pago'].date()).days < 40][:2]
        t['pagos'].append(dict(a, estado_pago='CANCELADO', fecha_pago=a['fecha_pago'] + timedelta(minutes=2), observaciones='Anulado: se cargó dos veces'))
        t['pagos'].append(dict(b, estado_pago='PENDIENTE', metodo_pago='TRANSFERENCIA', fecha_pago=self.h(self.atras(1), 16), observaciones='Transferencia sin acreditar'))
        filas, t['pagos'] = sorted(t['pagos'], key=lambda p: p['fecha_pago']), []
        for p in filas: mem = p.pop('mem'); self.nueva('pagos', membresia_id=mem, clave_idempotencia=None, **p)
        for x in sorted(self.asis, key=lambda x: x['_t']): self.nueva('asistencias', **{c: v for c, v in x.items() if c != '_t'})
        for x in sorted(self.aud, key=lambda x: x['fecha']): self.nueva('auditoria', **x)

    # ── Controles de coherencia ───────────────────────────────────────────────
    def controlar(self):
        t, H = self.t, self.hoy; ahora = datetime.combine(H, time(9, 59)); errores = []

        def ver(ok, que):
            if not ok: errores.append(que)
        comp = [p for p in t['pagos'] if p['estado_pago'] == 'COMPLETADO']; fondo = FONDO
        for c in t['cierre_caja']:
            f = c['fecha']; dia = [p for p in comp if p['fecha_pago'].date() == f]
            for met, col in (('EFECTIVO', 'total_efectivo'), ('TARJETA', 'total_tarjeta'), ('TRANSFERENCIA', 'total_transferencia')):
                ver(sum(p['monto'] for p in dia if p['metodo_pago'] == met) == c[col], f'caja {f}: {met} no coincide con los cobros')
            ver(len(dia) == c['cantidad_pagos'], f'caja {f}: cantidad de cobros')
            ver(sum(e['monto'] for e in t['egresos'] if e['fecha'] == f) == c['total_egresos'], f'caja {f}: gastos')
            ver(c['fondo_inicial'] == fondo, f'caja {f}: el fondo no es lo que se dejó el día anterior')
            ver(c['balance_calculado'] == fondo + c['total_efectivo'] - c['total_egresos'] >= 0, f'caja {f}: balance')
            ver(c['monto_contado'] - c['balance_calculado'] == c['diferencia'], f'caja {f}: diferencia'); fondo = c['deja_en_caja']
        abiertas = {d for d in {p['fecha_pago'].date() for p in comp} | {e['fecha'] for e in t['egresos']} if d < H} - {c['fecha'] for c in t['cierre_caja']}
        ver(self.sin_cerrar in abiertas and abiertas <= {self.sin_cerrar, H - UN}, f'cajas sin cerrar: {sorted(abiertas)}')
        for m in t['membresias']:
            ps = [p for p in comp if p['membresia_id'] == m['id']]
            ver(ps and ps[-1]['monto'] == m['precio'], f"membresía {m['id']}: no coincide con el último pago"); ver(m['fecha_vencimiento'] > m['fecha_inicio'], f"membresía {m['id']}: fechas")
        alta = {s['id']: s['fecha_inicio'] for s in t['socios']}
        ver(all(a['fecha'] >= alta[a['socio_id']] for a in t['asistencias']), 'hay ingresos antes del alta')
        ver(all(a['fecha'].weekday() != 6 for a in t['asistencias']), 'hay ingresos un domingo')
        for tabla, filas in t.items():
            ids = [f['id'] for f in filas if 'id' in f]; ver(len(ids) == len(set(ids)), f'{tabla}: ids repetidos')
            for f in filas:
                for c, v in f.items():
                    if isinstance(v, datetime): ver(v <= ahora, f'{tabla}.{c} en el futuro: {v}')
        for p in t['solicitudes_rutina']: ver(not p['tomada'] or p['creada'] <= p['tomada'] <= (p['resuelta'] or ahora), f"pedido {p['id']}: orden de fechas")
        for x in t['sesiones_entrenamiento']: ver(x['fecha'] in self.dias_socio[x['socio_id']], f"socio {x['socio_id']} entrenó sin venir el {x['fecha']}")
        cupos = {d['id']: d['cupo_maximo'] for d in t['disciplinas']}; fijos = Counter(i['disciplina_id'] for i in t['disciplina_inscripciones'])
        for (d, f, h), n in Counter((x['disciplina_id'], x['fecha'], x['hora_inicio']) for x in t['reservas_clase'] if x['estado'] in ('CONFIRMADA', 'ASISTIO')).items():
            ver(n + fijos[d] <= cupos[d], f'clase {d} del {f} {h}: {n + fijos[d]} de {cupos[d]}')
        rep = Counter((x['disciplina_id'], x['socio_id'], x['fecha'], x['hora_inicio']) for x in t['reservas_clase']); ver(max(rep.values()) == 1, 'reservas repetidas')
        for s in self.socios:
            if 'vence' in s: ver((s['mem']['vence'] - H).days == s['vence'], f"{s['nombre']} vence en {(s['mem']['vence'] - H).days}")
            if 'usa' in s: ver(self.usados(s, H) == s['usa'], f"{s['nombre']} usó {self.usados(s, H)} pases")
        ver(not self.camila['activo'], 'Camila tendría que estar dada de baja'); ver((self.franco['mem']['vence']) > H - timedelta(days=8), 'Franco canceló una membresía ya vencida')
        faltan = set(TABLAS) - {k for k, v in t.items() if v}; ver(not faltan, f'tablas vacías: {faltan}')
        return errores

    def texto(self):
        out = ['-- Datos inventados de la demo. Generado por datos-demo/generar_datos.py: no editar a mano.']
        for tabla in TABLAS:
            filas = self.t[tabla]; cols = list(filas[0])
            for k in range(0, len(filas), 400):
                out.append(f"INSERT INTO public.{tabla} ({', '.join(cols)}) VALUES\n" + ',\n'.join('(' + ', '.join(sql(f[c]) for c in cols) + ')' for f in filas[k:k + 400]) + ';')
            if 'id' in cols and tabla != 'configuracion_gimnasio': out.append(f"SELECT setval(pg_get_serial_sequence('public.{tabla}', 'id'), {max(f['id'] for f in filas)}, true);")
        return '\n'.join(out) + '\n'


TABLAS = ['configuracion_gimnasio', 'tarifas_membresia', 'socios', 'usuarios', 'membresias', 'pagos', 'egresos', 'cierre_caja', 'asistencias', 'disciplinas', 'disciplina_horarios', 'disciplina_inscripciones', 'reservas_clase', 'maquinas',
          'maquina_grupos', 'mantenimientos', 'ejercicios_catalogo', 'ejercicio_grupos', 'ejercicio_maquinas_requeridas', 'rutinas', 'rutina_dias', 'rutina_trenes', 'rutina_ejercicios', 'rutina_asignaciones', 'sesiones_entrenamiento',
          'progreso_ejercicio', 'solicitudes_rutina', 'fichas_medicas', 'notificaciones', 'recordatorios_cuota', 'acciones_retencion', 'bajas_socios', 'auditoria', 'backups', 'dispositivos_kiosco']

if __name__ == '__main__':
    listos = {}
    for n in range(1, 8):
        g = Gimnasio(LUNES_BASE + timedelta(days=n - 1))
        g.simular(); g.armar_caja(); g.armar_clases(); g.armar_rutinas(); g.armar_resto(); g.cerrar_tablas()
        mal = g.controlar()
        if mal: sys.exit(f'datos-{n} ({DIA_SQL[n - 1]}) no cierra, no se escribió nada:\n  ' + '\n  '.join(mal[:25]))
        listos[n] = g.texto(); t = g.t
        print(f"datos-{n} {DIA_SQL[n - 1]:9s} {len(g.socios)} socios ({sum(s['activo'] for s in g.socios)} activos) · {len(t['pagos'])} pagos · {len(t['asistencias'])} ingresos ({sum(not a['permitido'] for a in t['asistencias'])} denegados)"
              f" · {len(t['reservas_clase'])} reservas · {len(t['cierre_caja'])} cierres · {sum(len(v) for v in t.values())} filas")
        if '-v' in sys.argv: print('   ', ', '.join(f'{k} {len(t[k])}' for k in TABLAS), '\n    membresías', dict(Counter(m['estado_membresia'] for m in t['membresias'])), '· tareas', dict(Counter(a['estado'] for a in t['acciones_retencion'])))
    for n, txt in listos.items():
        with open(os.path.join(DESTINO, f'datos-{n}.sql.gz'), 'wb') as f: f.write(gzip.compress(txt.encode('utf-8'), mtime=0))
    with open(os.path.join(DESTINO, 'fecha-base.txt'), 'w', newline='\n') as f: f.write(LUNES_BASE.isoformat() + '\n')
