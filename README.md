# Gold Master Rewards

Demostración web de Gold Master RD. [Sitio público](https://gold-master-rewards-bz99.onrender.com/) · [Servicio en Render](https://dashboard.render.com/web/srv-dcbl38t9fdbs73butse0).

## Presentación de cinco minutos

1. Abrir la portada y entrar con **Alma**. Su cuenta Bronce comienza en 2,850 XP.
2. Abrir **Misiones**, completar **Tu primer paso** y consultar **Carrera**. La actividad inicial otorga 150 XP y alcanza Plata si se parte de la semilla original sin multiplicadores.
3. Abrir **Store**, añadir un artículo al carrito y confirmar el canje. En **Billetera** se puede consultar el asiento, adquirir GT ficticios y solicitar una transferencia.
4. En otra ventana privada, entrar con **Dirección** y abrir **Admin → Solicitudes**. Revisar los datos y decidir la transferencia. Los dos historiales reflejan la misma referencia.
5. Abrir **Admin → Finanzas** y simular una comisión usando un identificador nuevo. Revisar cashback, referente, misiones, reserva y cantidad retenida. Las cifras iniciales de 1,500 lotes equivalen a US$45,000 pagados.
6. En **Academy**, inscribirse y responder la evaluación. El curso inicial pregunta qué unidad mide el progreso educativo. La respuesta es **XP**. Los certificados tienen un identificador verificable.

Los accesos de prueba se entregan al titular por separado. Dirección, Control financiero y Docencia tienen permisos diferentes. Todos los nombres de miembros, clases, compras, operaciones y movimientos de fondos son ficticios.

## Componentes y ejecución

Python WSGI con Gunicorn, PostgreSQL con psycopg en Render y SQLite para desarrollo. Interfaz HTML/CSS/JavaScript servida por el mismo origen. No requiere servicios de Vantage, pagos, Zoom o inteligencia artificial.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export DEMO_KEY="$(python -c 'import secrets;print(secrets.token_hex(40))')"
export LOCAL_DB="$PWD/demo.sqlite"
python app.py
```

En desarrollo, abrir http://127.0.0.1:8100. Guardar la clave de entorno de forma privada antes de inicializar. La versión de Render exige DATABASE_URL. El Blueprint enlaza la base del proyecto en Virginia. Mantener el valor de DEMO_KEY en Render entre despliegues. La aplicación no incluye claves públicas de acceso administrativo ni el valor de ese secreto. El repositorio contiene exclusivamente el código.

| Área | Implementación |
|---|---|
| app.py, security.py | Autenticación con scrypt, sesiones en servidor de 8 h, cookies protegidas, recuperación con código rotativo, TOTP opcional, endpoints y proyección según rol. |
| db.py, backup.py | Transacción serializada en PostgreSQL, instantánea antes de la primera modificación de cada día y exportación gzip privada. |
| economy.py | Semilla, libro GT, reservas, conciliación, desbloqueo de referidos y XP. |
| actions.py, extras.py | Inventario, compras, solicitudes y aprobaciones, expedientes, soporte, catálogo y administración de reserva. |
| programs.py, learning.py, media.py | Etapas de comisión, campañas y descuentos, reglas territoriales, documentos versionados, clases, evaluaciones, imágenes y recursos educativos. |
| Interfaz web | Portada, acceso y registro, menú móvil y escritorio, áreas del cliente y consola administrativa. |
| verify_demo.py, browser_check.py | Pruebas WSGI con base temporal y recorridos con navegador en 390 y 1,420 píxeles. |

## Contabilidad

Las cantidades se guardan en enteros. Una unidad GT equivale a una milésima de dólar simulado. Las operaciones con lotes aceptan hasta dos decimales. Un lote recibido se distribuye inicialmente en 25,000 / 2,000 / 1,500 / 500 / 1,000 milésimas. Los importes de cada evento se guardan con el evento y sobreviven a cambios de configuración. Cuando falta un referente directo, su asignación queda sin adjudicar. El asiento de compra reduce los GT en circulación y su respaldo simulado. Una transferencia mueve la obligación entre miembros. La aprobación duplicada, el gasto superior al saldo y el ticket de comisión repetido se rechazan.

La reserva empresarial tiene seis partidas. Las asignaciones de misión se comprometen al publicarlas. La elevación de rango devenga el premio configurado en la semilla cuando hay saldo asignado en el presupuesto de rangos. Una falta de presupuesto nunca impide el ascenso educativo. El respaldo es un control contable ficticio, sin custodia bancaria.

## Pruebas y operación

```sh
python verify_demo.py
```

Ejecutar exclusivamente con DATABASE_URL y RENDER desactivadas para pruebas locales. Para el recorrido visual instalar Playwright en el entorno de pruebas e iniciar el servidor con el mismo DEMO_KEY. Ejecutar `GMR_URL=http://127.0.0.1:8100 python browser_check.py`; se puede indicar CHROME_BIN. Estas pruebas no reinician los datos publicados.

El superadministrador puede restaurar la semilla desde **Admin → Configuración** con contraseña y confirmación escrita. Esta acción elimina los cambios de la demostración y cierra las sesiones. La semilla recrea ejemplos con fechas relativas al día de restauración. Para una copia exportable, ejecutar `python backup.py copia-privada.json.gz` con acceso privado a la base. El archivo contiene información confidencial de autenticación y debe guardarse fuera del repositorio. Las instantáneas diarias residen en la misma base de datos y comparten su fecha de vencimiento.

## Alcance y límites

* Sin flujos monetarios reales. USDT, transferencias, adquisiciones y conciliaciones son simulaciones. Las notificaciones externas se registran como simuladas. Zoom admite enlaces manuales.
* Los datos y archivos están almacenados en PostgreSQL como un estado transaccional de baja concurrencia, apropiado para una presentación. Antes de operar a escala se requieren normalización de tablas, almacenamiento de objetos, trabajos en segundo plano y un plan externo de backups con ensayos de recuperación.
* Los archivos educativos individuales admiten hasta 3 MB. Las fotos PNG/JPEG admiten hasta 700 KB. Para cursos extensos se permite enlazar videos HTTPS. La carga comercial de videos largos requiere infraestructura adicional.
* La entrega incluye dos factores TOTP, recuperación con código y tres perfiles de equipo. Passkeys, entrega por correo, KYC real, Zoom/Vantage automatizados y conciliación bancaria permanecen pendientes.
* Las fechas se muestran en horario de Santo Domingo. No hay envíos físicos, servicios de mensajería ni retiro a cuentas externas.
* Los documentos son borradores versionados. La edición demostrativa requiere revisión legal, regulatoria, operativa y contractual antes de cualquier uso financiero.
* El servicio web y PostgreSQL se aprovisionaron en plan gratuito. La base creada en Render vence el 6 de enero de 2027 a las 8:28 p. m. en Santo Domingo. La continuidad posterior requiere decidir una migración o un plan persistente antes de esa fecha.

## Cobertura comprobada

Ocho pruebas de integración ejercitan registro y recuperación, privacidad de rutas, conciliación por etapas, distribución por lote, idempotencia, bloqueo de saldo, aprobación por dos personas, procesamiento de retiros, devolución de inventario de pedidos manuales, aceptación de versiones legales, autorización de reserva, multiplicador Founders, segundo factor, carga de material, exámenes, ascenso y restauración en base temporal. El recorrido visual cubre las once áreas de miembro y diez pestañas administrativas en escritorio y móvil. El catálogo utiliza arte y retratos ficticios creados para esta presentación.

La simulación de Zoom mantiene calendario, inscripción y asistencia interna. La recepción de operaciones de Vantage se demuestra con tickets introducidos por el administrador. La demo permite programar comunicados que aparecen al consultar el portal. Para operación continua se necesitan sincronización externa, notificaciones en segundo plano e infraestructura de producción. Las credenciales de prueba y el secreto de inicialización se mantienen fuera de GitHub.

**Exportación antes del vencimiento.** Dirección puede descargar una copia desde Admin → Configuración → Copia privada de la demostración. Se requiere volver a introducir la contraseña y el código del autenticador si está activado. La exportación excluye las sesiones activas. Conserva el archivo en almacenamiento privado. Para una migración, el operador debe restaurarlo en una base vacía, comprobar los totales de respaldo y reserva e iniciar nuevas sesiones.
