# Matriz de pruebas · Agente cotizador de importación

## Caso 1 — Normal
**Entrada:** 100 unidades a $8 FOB, arancel 12%, margen 30%, peso real 25 kg,
paquete 40×30×30 cm, flete $6.5/kg.

**Esperado:** el flete se cobra por peso real (25 kg > 7.2 kg volumétrico).

**Resultado real obtenido:**
```json
{
  "peso_volumetrico_kg": 7.2,
  "peso_cobrable_kg": 25,
  "criterio_flete": "peso real",
  "valor_fob": 800,
  "flete": 162.5,
  "valor_cif": 962.5,
  "arancel": 115.5,
  "igv": 194.04,
  "costo_total_importacion": 1272.04,
  "costo_unitario_landed": 12.72,
  "precio_venta_sugerido": 16.54
}
```
Coincide con lo esperado.

---

## Caso 2 — Límite (peso volumétrico domina)
**Entrada:** 10 unidades a $15 FOB, arancel 6%, margen 25%, peso real 2 kg,
paquete grande 60×50×40 cm, flete $7/kg.

**Esperado:** el paquete es grande pero liviano, así que el flete debe
cobrarse por peso volumétrico (24 kg), no por peso real (2 kg).

**Resultado real obtenido:**
```json
{
  "peso_volumetrico_kg": 24.0,
  "peso_cobrable_kg": 24.0,
  "criterio_flete": "peso volumétrico",
  "valor_fob": 150,
  "flete": 168.0,
  "valor_cif": 318.0,
  "arancel": 19.08,
  "igv": 60.67,
  "costo_total_importacion": 397.75,
  "costo_unitario_landed": 39.78,
  "precio_venta_sugerido": 49.72
}
```
Coincide con lo esperado: usó peso volumétrico correctamente.

---

## Caso 3 — Fallo (entrada inválida)
**Entrada:** cantidad = 0 (resto de valores válidos).

**Esperado:** el sistema debe rechazar el cálculo con un mensaje claro,
en vez de fallar con una división por cero o dar un resultado absurdo.

**Resultado real obtenido:**
```
ValueError: La cantidad debe ser mayor a 0
```
Coincide con lo esperado: error controlado y explicativo.

---

## Nota sobre el agente completo (con IA)
Estos tres casos se probaron primero directamente sobre `herramientas.py`
(sin usar créditos de Azure) para validar la lógica de negocio de forma
aislada y barata. Después se repitieron sobre el agente real
(`Agente_Cotizacion.py`) para confirmar que el `FunctionTool` funciona de
punta a punta.

---

## Verificación end-to-end sobre el agente real (Azure Foundry)

### Caso 1 — Normal (conversacional)
**Entrada del usuario:** "Quiero importar 100 audífonos a $8 cada uno,
arancel 12%, margen 30%. El paquete pesa 25 kg y mide 40x30x30 cm, el flete
cuesta $6.5 por kg."

**Resultado del agente:** desglose completo — FOB $800, flete $162.50
(por peso real, 25 kg > 7.2 kg volumétrico), CIF $962.50, arancel $115.50,
IGV $194.04, costo total $1,272.04, costo unitario $12.72, precio de venta
sugerido $16.54.

**Idéntico** al resultado obtenido en la prueba aislada del Caso 1. Esto
confirma que el modelo extrajo correctamente los 9 parámetros desde lenguaje
natural y que la función se ejecutó sin alterar la lógica.

### Caso 2 — Datos incompletos (límite)
**Entrada del usuario:** mensaje vago sin datos numéricos (ej. "quiero
cotizar una importación").

**Resultado del agente:** en vez de inventar valores, respondió pidiendo
explícitamente los 7 datos necesarios (precio FOB, cantidad, arancel,
margen, peso, dimensiones, tarifa de flete), con un ejemplo de formato para
cada uno.

Coincide con lo esperado: el agente no alucina datos que no tiene.

### Caso 3 — Fallo (entrada inválida vía conversación)
**Entrada del usuario:** cantidad = 0 y peso real = 0 kg (resto de valores
completados).

**Resultado del agente:** detectó y explicó **ambos** errores por separado
("cantidad debe ser mayor a 0", "peso real de 0 kg no es válido"), sin
intentar calcular con datos inválidos, y pidió los valores corregidos.

Coincide con lo esperado: el error de `herramientas.py` se propagó
correctamente hasta la respuesta conversacional del agente.
