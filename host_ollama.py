import asyncio
import json
import sys
import time
import httpx
# Importamos el cliente MCP y los parámetros para lanzar servidores por STDIO
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

# Configuración del modelo local en Ollama y ruta de nuestro servidor
MODELO = "llama3.2"
OLLAMA = "http://localhost:11434/api/chat"
SERVIDOR = "server.py"


async def main(pregunta: str) -> None:
    # 1. Configuramos cómo arrancar el servidor MCP como un subproceso por STDIO
    # sys.executable apunta al Python de nuestro entorno virtual (.venv)
    servidor = StdioServerParameters(command=sys.executable, args=[SERVIDOR])

    # 2. Abrimos la conexión con el servidor MCP (hace el handshake 'initialize')
    async with Client(servidor) as mcp:
        # Pedimos al servidor la lista de herramientas disponibles (tools/list)
        tools = (await mcp.list_tools()).tools
        print(f"[host] servidor conectado: {len(tools)} tools -> {[t.name for t in tools]}")

        # 3. Adaptamos cada herramienta MCP al formato que entiende Ollama (function calling)
        herramientas = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.input_schema,  
                },
            }
            for t in tools
        ]

        # 4. Preparamos el historial de conversación (instrucción del sistema + pregunta)
        mensajes = [
            {
                "role": "system",
                "content": (
                    "Eres un asistente meteorológico. Responde en español de forma breve. "
                    "Usa siempre la herramienta tiempo_actual cuando pregunten por el clima de una ciudad."
                ),
            },
            {"role": "user", "content": pregunta},
        ]

        print(f"Tú: {pregunta}")

        # 5. Bucle de conversación entre el LLM (Ollama) y el servidor MCP
        async with httpx.AsyncClient(timeout=300) as http:
            # Limitamos a 4 vueltas máximo para evitar bucles infinitos
            for vuelta in range(4):
                t0 = time.time()
                # Enviamos los mensajes y las herramientas disponibles a Ollama
                r = await http.post(
                    OLLAMA,
                    json={
                        "model": MODELO,
                        "messages": mensajes,
                        "tools": herramientas,
                        "stream": False,
                        "keep_alive": 0,
                        "options": {"temperature": 0, "num_predict": 200},
                    },
                )
                msg = r.json()["message"]
                print(f"[llm] vuelta {vuelta + 1} ({time.time() - t0:.0f} s)")
                mensajes.append(msg)

                # Si el modelo NO pide usar ninguna herramienta, imprimimos su respuesta final y salimos
                if not msg.get("tool_calls"):
                    print(f"Asistente: {msg['content']}")
                    return

                # Si el modelo SÍ pide ejecutar una o más herramientas:
                for llamada in msg["tool_calls"]:
                    nombre = llamada["function"]["name"]
                    args = llamada["function"]["arguments"]
                    print(f"  [host] tools/call -> {nombre}({json.dumps(args, ensure_ascii=False)})")

                    # Ejecutamos la herramienta en nuestro servidor MCP (tools/call)
                    res = await mcp.call_tool(nombre, args)

                    # Extraemos el texto devuelto por el servidor MCP
                    texto = "\n".join(c.text for c in res.content if getattr(c, "text", None))
                    print(f"  [servidor] <- {texto}")

                    # Añadimos el resultado al historial para que Ollama lo lea en la siguiente vuelta
                    mensajes.append({"role": "tool", "content": texto, "tool_name": nombre})


if __name__ == "__main__":
    # Lee la pregunta pasada por terminal o usa una por defecto
    pregunta_usuario = " ".join(sys.argv[1:]) or "¿Qué tiempo hace ahora mismo en Granada y en París?"
    asyncio.run(main(pregunta_usuario))
