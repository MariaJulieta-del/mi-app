# Guion de la demo: un día en el gimnasio

**Duración:** 23 minutos, después de 6 y medio de diapositivas. Total: 29 y medio.
**Demo:** https://gymtrack-demo.vercel.app
**Todo en una sola ventana.** Se cambia de rol con **Cerrar sesión** y otro botón «Entrar como…». Así la socia, el profesor y la dueña ven los mismos datos.

> Cada ventana de incógnito nueva recibe su propia copia de los datos, limpia. Si abrís dos ventanas distintas, lo que hacés en una **no** se ve en la otra.

## Los personajes

| Socio | DNI | Qué le pasa |
|---|---|---|
| Sofía Martínez | 30100000 | Al día, pero la cuota vence en 3 días. Es la socia de la app |
| Mateo Fernández | 30123757 | Plan de 12 pases: al entrar le queda 1 |
| Valentina López | 30115838 | Ya usó los 8 pases del mes |
| Camila Sosa | 30147514 | Dada de baja |
| Diego Ramírez | 30107919 | Cuota vencida hace 2 días |

## Antes de empezar

**Dos días antes (sábado 19)**
- [ ] Abrir la demo y entrar con los tres roles. Si no carga, en Supabase tocar **Resume project** en `gymtrack-demo` y después en Render **Manual Deploy → Restart service**.
- [ ] Correr el ensayo: `python pruebas-demo/ensayar_guion.py`. Tiene que decir `0 con problemas`.

**El lunes 21, una hora antes**
- [ ] Abrir https://gymtrack-demo.onrender.com/api/v1/auth/demo. Tiene que decir `"estado":"ok"`. Dormido tarda cerca de 1 minuto.
- [ ] Repetirlo 5 minutos antes de pasar: el servidor se duerme a los 15 minutos sin uso.

**Al sentarse**
- [ ] Una ventana de incógnito **nueva**, en la pantalla de entrada (es la copia limpia: no hay que reiniciar nada).
- [ ] Zoom del navegador al 110 % y notificaciones de la PC apagadas.
- [ ] El PowerPoint abierto en la diapositiva 1, con Alt+Tab probado.
- [ ] Este guion a mano, con los DNI.
- [ ] Un celular con datos móviles, por si falla el wifi.

## 1. Abrir el gimnasio · 2:30 · Dueña · habla Julieta

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 1.1 | **Entrar como dueño** | El Inicio, con «Máquinas con mantenimiento pendiente» en rojo |
| 1.2 | Señalar **Socios en riesgo** | Rocío Luna: «Pagó y nunca vino» |
| 1.3 | Menú **Pagos** → la fecha que está en el cartel amarillo | ⚠ «Quedaron cajas sin cerrar» y la caja de ese día, abierta |

> «Son las ocho y abrimos. El sistema ya hizo la primera tarea: avisa qué quedó pendiente. Hay una cinta con falla, socios que dejaron de venir y una caja del día anterior que nadie cerró. Antes, esto dependía de que alguien se acordara.»

## 2. La recepción · 4:00 · Dueña · habla Lucas

Menú **Acceso**. Escribir el DNI y **Enter**.

| # | DNI | Qué tiene que aparecer |
|---|---|---|
| 2.1 | `30100000` (Sofía) | 🟡 ACCESO PERMITIDO · ATENCIÓN, «La membresía vence en 3 días» |
| 2.2 | `30100000` otra vez | 🟡 «Ya había ingresado hoy (no consume otro pase)» |
| 2.3 | `30123757` (Mateo) | 🟡 «Le queda 1 pase este mes» |
| 2.4 | `30115838` (Valentina) | 🔴 ACCESO DENEGADO, «usó los 8 pases del mes» y cuándo se renuevan |
| 2.5 | `30147514` (Camila) | 🔴 «el socio está dado de baja» |
| 2.6 | `99999999` | 🔴 «No existe un socio con DNI: 99999999» |
| 2.7 | `30107919` (Diego) | 🔴 «membresía vencida. Debe renovar para ingresar» |

> «El color alcanza para saber qué hacer, pero siempre dice el motivo. Sofía pasa, y de paso le avisamos que le vence la cuota. Si sale y vuelve a entrar, no le gasta otro pase. Valentina pagó, pero ya usó sus ocho. Y Diego tiene la cuota vencida: vamos a cobrarle. Abajo queda registrado todo, también los rechazados.»

## 3. Cobrarle a Diego · 2:30 · Dueña · habla Lucas

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 3.1 | **Pagos → Registrar pago** → escribir `Diego Ram` → elegirlo | «Vencida», «Venció hace 2 días» |
| 3.2 | **Pase libre mensual → Efectivo → Cobrar $28.000** | ✅ «Cobro registrado» y hasta cuándo queda activa |
| 3.3 | Menú **Acceso** → `30107919` | 🟢 ACCESO PERMITIDO |

> «Un cobro hace tres cosas a la vez: registra el pago, renueva la membresía y suma a la caja. Como estaba vencida, arranca hoy; si hubiera pagado antes, se le sumaban los días. Si alguien hace doble clic, no se cobra dos veces. Y ahora Diego pasa.»

## 4. Un alta con error · 2:00 · Dueña · habla Lucas

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 4.1 | **Socios → Nuevo socio**. Nombre `Pedro`, apellido `Prueba`, DNI `30100000`, **Pase libre mensual**, **Efectivo**, **Registrar y cobrar** | 🔴 Avisa que ese DNI ya existe. No se guarda ni se cobra |
| 4.2 | **Cancelar** | Vuelve al listado |

> «Cargamos a Pedro con el DNI de Sofía, un error común. El servidor lo frena, y tampoco registra el cobro: o se guarda todo, o no se guarda nada.»

## 5. La app de la socia · 3:00 · Socia · habla Julieta

Achicar la ventana al ancho de un celular (o F12 y Ctrl+Shift+M). **Cerrar sesión → Entrar como socio**.

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 5.1 | Mirar el Inicio | La rutina de hoy y «Vence en 3 días» |
| 5.2 | **Rutina → Pedir una a medida** → Fuerza, 3 días, `Quiero mejorar la sentadilla` → **Enviar pedido** | ✅ «Pediste una rutina personalizada» |
| 5.3 | **Clases** → un día que tenga Spinning → **Lista de espera** | 🔴 «Completa · 2 en espera». Sofía queda en la lista |

> «Sofía entra desde su celular. Hace 7 semanas que hace la misma rutina y la app se lo avisa, así que pide otra. Después quiere ir a Spinning, pero está completo: queda en lista de espera. Si alguien cancela, pasa el primero que esté al día, y le llega el aviso.»

## 6. El profesor · 4:00 · Profesor · habla Lucas

Volver a la ventana ancha. En la app: **Yo → Cerrar sesión → Entrar como profesor**.

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 6.1 | Mirar **Hoy** | Pedidos de rutina y socios para no perder |
| 6.2 | Señalar el menú | No están Pagos, Reportes ni Auditoría |
| 6.3 | Escribir `/pagos` al final de la dirección | 🔒 No entra: vuelve a Hoy |
| 6.4 | **Rutinas → Pedidos** | El pedido de Sofía, con su mensaje |
| 6.5 | En Sofía: **Lo tomo** | «Lo estás armando vos» |
| 6.6 | En Belén Peralta: la **✕** → escribir `no` | 🔒 **Descartar** queda apagado: hay que explicar el motivo |
| 6.7 | **Volver** | |
| 6.8 | En Sofía: **Asignar plantilla → Usar una plantilla → Fuerza 3 días → Asignar** | ✅ Rutina asignada. El pedido se cierra solo |
| 6.9 | **Máquinas → Mantenimiento** | La cinta N.º 12: «se frena sola a los 10 minutos» |

> «El profesor no ve la plata. Y no es solo el menú: si escribe la dirección a mano, tampoco entra, y el servidor rechaza el pedido. Toma el pedido de Sofía, así otro profe no lo repite. Si quisiera descartar uno, tiene que decir por qué, porque ese mensaje le llega al socio.»

## 7. Vuelve la socia · 1:30 · Socia · habla Julieta

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 7.1 | **Cerrar sesión → Entrar como socio → Rutina** | «Fuerza 3 días» y «Tu profe te armó…» |
| 7.2 | **Entrenar** | La entrada en calor, con imagen y series |

> «Sofía ya tiene su rutina nueva. Toca Entrenar y la app la lleva ejercicio por ejercicio. Anota el peso y eso alimenta su progreso.»

## 8. Cerrar el día · 3:30 · Dueña · habla Julieta

**✕ → Yo → Cerrar sesión → Entrar como dueño**.

| # | Clic | Qué tiene que aparecer |
|---|---|---|
| 8.1 | **Pagos** | Los $28.000 de Diego en «Cobros en efectivo» |
| 8.2 | **Agregar** un gasto sin llenar nada | 🔴 «Faltan datos» |
| 8.3 | En «¿Cuánto efectivo hay?» escribir **$1.000 menos** de lo que dice «Debería haber» | 🔴 La diferencia: faltan $1.000 |
| 8.4 | Señalar el botón de cerrar | 🔒 Apagado: pide contar por qué no cuadra |
| 8.5 | Nota: `Vuelto mal dado a la mañana` → **Cerrar caja de hoy** → confirmar | ✅ «Caja cerrada · faltan $1.000» |
| 8.6 | **Auditoría** | Todo lo que hicimos, con usuario y hora |
| 8.7 | **Reportes** | Ingresos por mes y planes más vendidos |

> «El efectivo que cobramos a la mañana ya está en la caja. Contamos y faltan mil pesos. El sistema no deja cerrar sin explicarlo. Y en la auditoría queda todo el día: quién cobró, quién asignó la rutina, quién cerró. Eso es GymTrack. Gracias, ¿preguntas?»

## Si falta tiempo

Saltear, en este orden: bloque 4 (2:00), paso 6.9, paso 8.7, paso 6.6.

## Plan B

| Si pasa esto | Hacer esto |
|---|---|
| «Despertando el servidor…» | Seguir hablando: tarda cerca de 1 minuto. Contar los personajes |
| Un paso no sale | No insistir. Decir qué tenía que pasar y seguir con el bloque siguiente |
| Se mezclaron los datos | Ventana de incógnito nueva: arranca limpia |
| Se cortó internet | Compartir datos desde el celular |
| La demo no levanta | Mostrar las capturas de [plan-b](plan-b/), numeradas igual que los pasos |

## Preguntas probables

**¿Los datos son reales?** No. Es una demo con datos de prueba generados por un script, en una base separada. El sistema real está publicado aparte.

**¿Lo está usando un gimnasio?** Todavía no. El Gimnasio Aires fue la base del relevamiento. Las pruebas con usuarios fueron informales.

**¿Cómo saben que funciona?** Hay 18 recorridos automáticos con 486 verificaciones, y 30 pruebas unitarias en el repositorio. Este mismo guion se ensaya con un navegador automático.

**¿Cómo controlan los permisos?** Al entrar, el servidor entrega un token firmado con el rol. En cada pedido revisa ese rol. Ocultar el menú es solo comodidad.

**¿Y las contraseñas?** Se guardan con BCrypt, que no se puede revertir. Después de 5 intentos fallidos del personal, hay que esperar 15 minutos.

**¿Qué pasa si dos personas cobran a la vez, o hay doble clic?** Cada cobro lleva una clave única. Si llega dos veces, el servidor devuelve el primero y no cobra de nuevo.

**¿Por qué cambia el QR?** Se renueva cada 30 segundos para que no sirva una foto vieja.

**¿Por qué Scrum, si eran dos?** Porque el alcance se fue precisando a medida que conocíamos el negocio. Cada sprint cerraba con algo para mostrar.

**¿Por qué tantas horas más que las estimadas?** 478 contra 412. Nos quedamos cortos sobre todo en el último sprint: 118 contra 90, con la publicación y la seguridad.

**¿Usaron inteligencia artificial?** Responder con la verdad: en qué partes ayudó y qué revisaron ustedes.

**¿Qué le falta?** Usarlo unos meses en un gimnasio para medir si mejora la retención. Quedaron fuera la factura electrónica y el cobro en línea.

**¿Se puede perder la información?** Hay una copia automática cada 24 horas y se guardan las últimas 14.
