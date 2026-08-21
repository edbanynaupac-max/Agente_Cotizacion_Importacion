# Agente cotizador de importación

Agente construido con **Microsoft Foundry (Azure AI Projects 2.4.0) + Python**,
para el trabajo final del microprograma "Agentes de IA con Microsoft Foundry + Python".

## El problema

Para un importador con conocimientos básicos y características de su producto, este agente ayuda a calcular el costo
total de importar un producto y el precio de venta sugerido, usando una
función que combina flete por peso cobrable (real vs. volumétrico), arancel,
IGV y margen deseado. Entrega una cotización con desglose de costos y evita
errores de cálculo manual que hacen perder margen sin darse cuenta.

## Arquitectura

```
Usuario (lenguaje natural)
        │
        ▼
Agente (PromptAgentDefinition + instrucciones)
        │
        ▼
¿Necesita calcular? ──► FunctionTool: calcular_cotizacion()
        │                        │
        │                        ▼
        │              herramientas.py (lógica pura, sin IA)
        │                        │
        ◄────────────────────────┘
        ▼
Respuesta con desglose de costos
```

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
az login
```

Completa `.env` con tu `PROJECT_ENDPOINT` y `MODEL_DEPLOYMENT_NAME` reales
(no los subas a git).

## Uso

```bash
cd src
python agente.py
```

Ejemplo de conversación:
```
Tú: quiero importar 100 audífonos a $8 cada uno desde China, arancel 12%,
    quiero un margen de 30%. El paquete pesa 25 kg y mide 40x30x30 cm,
    el flete cuesta $6.5 por kg.
Agente: [desglose de costos y precio de venta sugerido]
```

## Pruebas

Ver [`docs/pruebas.md`](docs/pruebas.md) para la matriz de 3 casos
(normal, límite, fallo) con resultado esperado vs. real.

## Herramientas usadas

- `azure-ai-projects` 2.4.0 (Prompt Agent + Responses API)
- `azure-identity` (autenticación con `DefaultAzureCredential`)
- Function tool en Python puro (sin dependencias externas)

## Riesgos y límites conocidos

- El agente **no inventa** tasas de arancel ni de flete: si el usuario no
  las da, debe preguntarlas (definido en las instrucciones de sistema).
- El cálculo de IGV usa la tasa vigente en Perú (18%), fija en el código;
  cambiar de país requeriría parametrizarla.
- No valida boletos ni formatos SUNAT reales; es una estimación, no un
  documento aduanero oficial.

## Siguientes pasos posibles

- Agregar seguro internacional al cálculo de CIF.
- Permitir múltiples productos en una sola cotización.
- Exponerlo con FastAPI (visto en Sesión 3) para uso desde una interfaz web.

## Limpieza

El script elimina automáticamente el agente y la conversación de prueba al
finalizar (`finally` en `agente.py`), para no consumir cuota innecesaria.
