
import json
import os

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FunctionTool, PromptAgentDefinition, Tool
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from openai.types.responses.response_input_param import (
    FunctionCallOutput,
    ResponseInputParam,
)

from herramientas import calcular_cotizacion

load_dotenv()

AGENT_NAME = "agente-cotizador-importacion"

INSTRUCCIONES = (
    "Eres un asistente para un importador/emprendedor peruano. "
    "Tu tarea es ayudar a calcular el costo total de importar un producto "
    "y sugerir un precio de venta, usando la herramienta 'calcular_cotizacion'. "
    "Si el usuario no te da todos los datos necesarios (precio unitario, cantidad, "
    "arancel en %, margen deseado en %, peso real en kg, dimensiones del paquete "
    "en cm, y tarifa de flete por kg), pídeselos antes de calcular. "
    "No inventes valores de arancel ni de flete: si no los tienes, pregúntalos. "
    "Explica el resultado de forma clara, mostrando el desglose de costos. "
    "Si detectas un dato inválido (negativo, cero en cantidad, etc.), explica "
    "el problema en vez de intentar calcular igual."
)

# --- 1. Definir el schema de la función para que el modelo sepa cómo llamarla ---
cotizador_tool = FunctionTool(
    name="calcular_cotizacion",
    description=(
        "Calcula el costo total de importar un producto (FOB, flete por peso "
        "cobrable, arancel, IGV) y el precio de venta sugerido según el margen."
    ),
    parameters={
        "type": "object",
        "properties": {
            "precio_unitario": {"type": "number", "description": "Precio FOB por unidad en USD"},
            "cantidad": {"type": "integer", "description": "Cantidad de unidades a importar"},
            "arancel_pct": {"type": "number", "description": "Arancel en porcentaje, ej. 12 para 12%"},
            "margen_pct": {"type": "number", "description": "Margen de ganancia deseado en porcentaje"},
            "peso_real_kg": {"type": "number", "description": "Peso real total del envío en kg"},
            "largo_cm": {"type": "number", "description": "Largo del paquete en cm"},
            "ancho_cm": {"type": "number", "description": "Ancho del paquete en cm"},
            "alto_cm": {"type": "number", "description": "Alto del paquete en cm"},
            "tarifa_flete_por_kg": {"type": "number", "description": "Tarifa de flete en USD por kg cobrable"},
        },
        "required": [
            "precio_unitario", "cantidad", "arancel_pct", "margen_pct",
            "peso_real_kg", "largo_cm", "ancho_cm", "alto_cm", "tarifa_flete_por_kg",
        ],
        "additionalProperties": False,
    },
    strict=True,
)


def main():
    project = AIProjectClient(
        endpoint=os.environ["PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )
    openai = project.get_openai_client()

    tools: list[Tool] = [cotizador_tool]
    agent = None
    conversation = None

    try:
        # --- 2. Crear el agente con la herramienta registrada ---
        agent = project.agents.create_version(
            agent_name=AGENT_NAME,
            definition=PromptAgentDefinition(
                model=os.environ["MODEL_DEPLOYMENT_NAME"],
                instructions=INSTRUCCIONES,
                tools=tools,
            ),
        )
        print(f"Agente creado: {agent.name} (v{agent.version})\n")

        conversation = openai.conversations.create()

        # --- 3. Loop simple de conversación por consola (CLI) ---
        print("Agente cotizador listo. Escribe 'salir' para terminar.\n")
        while True:
            texto = input("Tú: ")
            if texto.strip().lower() in {"salir", "exit", "quit"}:
                break

            response = openai.responses.create(
                input=texto,
                conversation=conversation.id,
                extra_body={
                    "agent_reference": {"name": agent.name, "type": "agent_reference"}
                },
            )

            # --- 4. Si el modelo pidió ejecutar la función, la corremos ---
            input_list: ResponseInputParam = []
            for item in response.output:
                if item.type == "function_call" and item.name == "calcular_cotizacion":
                    argumentos = json.loads(item.arguments)
                    try:
                        resultado = calcular_cotizacion(**argumentos)
                        salida = json.dumps(resultado, ensure_ascii=False)
                    except ValueError as error:
                        # Caso de fallo controlado: dato inválido de entrada
                        salida = json.dumps({"error": str(error)}, ensure_ascii=False)

                    input_list.append(
                        FunctionCallOutput(
                            type="function_call_output",
                            call_id=item.call_id,
                            output=salida,
                        )
                    )

            if input_list:
                # --- 5. Pedimos la respuesta final ya con el resultado calculado ---
                response = openai.responses.create(
                    input=input_list,
                    conversation=conversation.id,
                    extra_body={
                        "agent_reference": {"name": agent.name, "type": "agent_reference"}
                    },
                )

            print(f"Agente: {response.output_text}\n")

    finally:
        # --- Limpieza: evita dejar recursos de prueba consumiendo cuota ---
        if conversation is not None:
            openai.conversations.delete(conversation_id=conversation.id)
        if agent is not None:
            project.agents.delete_version(agent_name=agent.name, agent_version=agent.version)
        openai.close()
        project.close()


if __name__ == "__main__":
    main()