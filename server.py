import logging
import sys
import httpx
# Importamos la clase MCPServer del SDK oficial de MCP
from mcp.server.mcpserver import MCPServer

# CONFIGURACIÓN DE LOGS
# En el transporte STDIO, la salida estándar (stdout) se usa exclusivamente
# para enviar mensajes JSON-RPC entre el servidor y el agente.
# Si usamos print(), romperíamos la comunicación. Por eso enviamos todos
# los mensajes de registro a sys.stderr (salida de error estándar).
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="[tiempo-mcp] %(levelname)s: %(message)s",
)
log = logging.getLogger("tiempo-mcp")

# INICIALIZACIÓN DEL SERVIDOR MCP

# Creamos la instancia del servidor con un nombre identificativo.
mcp = MCPServer("tiempo")

# Diccionario con las ciudades permitidas y sus coordenadas (latitud, longitud)
CIUDADES = {
    "granada": (37.1773, -3.5986),
    "madrid": (40.4168, -3.7038),
    "barcelona": (41.3874, 2.1686),
    "sevilla": (37.3891, -5.9845),
    "valencia": (39.4699, -0.3763),
    "bilbao": (43.2630, -2.9350),
}


#  DEFINICIÓN DE LA HERRAMIENTA (TOOL)
# El decorador @mcp.tool() convierte esta función de Python en una herramienta
# visible para el LLM. El SDK lee los tipos (ciudad: str) y el docstring
# para generar automáticamente el esquema JSON (inputSchema) en tools/list.
@mcp.tool()
async def tiempo_actual(ciudad: str) -> str:
    """Obtiene la temperatura actual y la velocidad del viento de una ciudad española.

    Utiliza esta herramienta cuando el usuario pregunte por el clima o tiempo actual.

    Args:
        ciudad: Nombre de la ciudad. Valores soportados: Granada, Madrid, Barcelona, Sevilla, Valencia o Bilbao.
    """
    # Quitamos espacios sobrantes y pasamos a minúsculas
    ciudad_norm = ciudad.strip().lower()

    # VALIDACIÓN DE ENTRADA: Comprobamos si la ciudad está en nuestra lista
    if ciudad_norm not in CIUDADES:
        log.warning("La ciudad no está en la lista permitida %r", ciudad)
        disponibles = ", ".join(c.capitalize() for c in CIUDADES)
        return f"Error: la ciudad '{ciudad}' no está permitida. Ciudades válidas: {disponibles}."

    # Extraemos latitud y longitud de la ciudad válida
    lat, lon = CIUDADES[ciudad_norm]
    log.info("Consultando Open-Meteo para %s (lat=%s, lon=%s)", ciudad_norm, lat, lon)

    # URL y parámetros para consultar la API de Open-Meteo
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,wind_speed_10m",
    }

    # Hacemos la petición HTTP asíncrona usando httpx
    async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "mcp-tiempo/1.0"}) as cliente:
        try:
            respuesta = await cliente.get(url, params=params)
            # Si la API devuelve un error HTTP (404, 500...), lanza una excepción
            respuesta.raise_for_status()
            # Convertimos la respuesta JSON en un diccionario de Python
            datos = respuesta.json()
            clima = datos["current"]

            # Devolvemos un texto claro que el LLM leerá para responder al usuario
            return (
                f"Tiempo actual en {ciudad_norm.capitalize()}: "
                f"{clima['temperature_2m']} °C | Viento: {clima['wind_speed_10m']} km/h"
            )
        except Exception as e:
            # Capturamos cualquier fallo de red para que el servidor no se caiga
            log.error("Error al consultar la API meteorológica: %s", e)
            return f"Error de conexión con el servicio del tiempo: {e}"


if __name__ == "__main__":
    log.info("Arrancando servidor MCP 'tiempo' por STDIO...")
    # Inicia el bucle de escucha de mensajes JSON-RPC por entrada/salida estándar (STDIO)
    mcp.run()
