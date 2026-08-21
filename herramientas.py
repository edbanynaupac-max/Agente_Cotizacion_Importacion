"""
Herramientas de negocio para el agente cotizador de importación.

Esta función es Python puro: no sabe nada de IA ni de Azure.
El agente solo la va a "llamar" cuando el modelo decida que la necesita.
Separarla así facilita probarla de forma aislada (ver docs/pruebas.md).
"""

IGV_PCT = 18.0  # IGV vigente en Perú, sobre base imponible (CIF + arancel)
DIVISOR_VOLUMETRICO = 5000  # estándar para carga aérea (cm3 -> kg)


def calcular_cotizacion(
    precio_unitario: float,
    cantidad: int,
    arancel_pct: float,
    margen_pct: float,
    peso_real_kg: float,
    largo_cm: float,
    ancho_cm: float,
    alto_cm: float,
    tarifa_flete_por_kg: float,
) -> dict:
    """
    Calcula el costo total de importación y el precio de venta sugerido.

    Reglas de validación (casos límite/fallo que declara el agente):
    - Todos los valores numéricos deben ser mayores a 0.
    - El arancel y el margen se expresan en porcentaje (ej. 12 = 12%).
    - El flete se cobra por el mayor entre peso real y peso volumétrico.
    """
    # --- Validación de entrada (evita cálculos absurdos o crash silencioso) ---
    valores = {
        "precio_unitario": precio_unitario,
        "cantidad": cantidad,
        "arancel_pct": arancel_pct,
        "margen_pct": margen_pct,
        "peso_real_kg": peso_real_kg,
        "largo_cm": largo_cm,
        "ancho_cm": ancho_cm,
        "alto_cm": alto_cm,
        "tarifa_flete_por_kg": tarifa_flete_por_kg,
    }
    for nombre, valor in valores.items():
        if valor is None:
            raise ValueError(f"Falta el parámetro obligatorio: {nombre}")
        if valor < 0:
            raise ValueError(f"'{nombre}' no puede ser negativo (recibido: {valor})")

    if cantidad == 0:
        raise ValueError("La cantidad debe ser mayor a 0")

    # --- Peso cobrable: el mayor entre peso real y peso volumétrico ---
    peso_volumetrico = (largo_cm * ancho_cm * alto_cm) / DIVISOR_VOLUMETRICO
    peso_cobrable = max(peso_real_kg, peso_volumetrico)
    criterio_flete = "peso volumétrico" if peso_volumetrico > peso_real_kg else "peso real"

    flete = peso_cobrable * tarifa_flete_por_kg

    # --- Cálculo de costos de importación ---
    valor_fob = precio_unitario * cantidad
    valor_cif = valor_fob + flete
    arancel = valor_cif * (arancel_pct / 100)
    base_imponible = valor_cif + arancel
    igv = base_imponible * (IGV_PCT / 100)
    costo_total = base_imponible + igv
    costo_unitario = costo_total / cantidad
    precio_venta_sugerido = costo_unitario * (1 + margen_pct / 100)

    return {
        "peso_volumetrico_kg": round(peso_volumetrico, 2),
        "peso_cobrable_kg": round(peso_cobrable, 2),
        "criterio_flete": criterio_flete,
        "valor_fob": round(valor_fob, 2),
        "flete": round(flete, 2),
        "valor_cif": round(valor_cif, 2),
        "arancel": round(arancel, 2),
        "igv": round(igv, 2),
        "costo_total_importacion": round(costo_total, 2),
        "costo_unitario_landed": round(costo_unitario, 2),
        "precio_venta_sugerido": round(precio_venta_sugerido, 2),
    }