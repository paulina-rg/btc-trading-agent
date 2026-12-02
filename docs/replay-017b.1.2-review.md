# 017.B.1.2 — Corrección de inicialización del replay

La ejecución 017.B.1.1 devolvió ValueError; Status mostró checkpoint 0,
0 días, 0 inferencias válidas y 0 fallos registrados. La revisión externa
reprodujo el bloqueo con velas sintéticas de precios decimales: prepare_day
serializaba la referencia inicial como 50000.00, aunque append exigía 50000.
Se conserva el guard estricto; para una cartera sin BTC, la referencia es
exactamente el efectivo. Con BTC se conserva la fórmula original.

No se modifica la política financiera, los modelos, las configuraciones ni
las reglas de autorización. Se conserva la preparación anterior, su preflight,
la autorización y la base experimental. La nueva preparación usa
`data/replay/authentic-017b.1.2/preparation.json` y requiere nueva identidad,
preflight conocido y autorización TE. Los comandos de la guía anterior siguen
siendo aplicables sustituyendo la ruta de preparación por la nueva; no
reutilizar los archivos de autorización de 017.B.1.1.

Pruebas nuevas: 20 combinaciones de estrategia/escenario y escala decimal,
más una comprobación de referencia con posición. No se autoriza TE al aplicar
esta corrección. No se ejecutan inferencias ni operaciones reales.
