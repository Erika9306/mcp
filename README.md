# Servidor MCP del Tiempo (Transporte STDIO)

Servidor **Model Context Protocol (MCP)** desarrollado en Python con `uv` y el SDK oficial (`mcp[cli]`), que expone una herramienta meteorológica conectada a la API pública y gratuita de **Open-Meteo** .

---


## Herramientas expuestas (`tools/list`)

### `tiempo_actual(ciudad: str) -> str`
Consulta la temperatura actual (°C) y la velocidad del viento (km/h) en tiempo real mediante `https://open-meteo.com`.

* **Validación de entradas en el servidor:** Normaliza el texto recibido y comprueba que la ciudad pertenezca al catálogo soportado (`Granada`, `Madrid`, `Barcelona`, `Sevilla`, `Valencia`, `Bilbao`). Si se solicita cualquier otra ciudad, rechaza la petición devolviendo un mensaje de error controlado sin llamar a la API externa.
* **Buenas prácticas STDIO:** Todo el sistema de registro (`logging`) está redirigido estrictamente a `sys.stderr` para no interferir con el canal JSON-RPC de `stdout`.

---

## Ejecución y pruebas

### Prueba de punta a punta con Ollama (Local)
Arranca el cliente `host_ollama.py`, el cual levanta automáticamente `server.py` como subproceso por STDIO, descubre las herramientas mediante `tools/list` y resuelve consultas válidas e inválidas:

```bash
uv run python host_ollama.py "¿Qué tiempo hace en Granada y en París?"
```


---
## ¿Por qué se utiliza Ollama como cliente MCP?

Aunque el proyecto incluye el archivo `.mcp.json` para su conexión directa en clientes comerciales como **Claude Code** o **VS Code**, la validación de extremo a extremo se ha implementado con **Ollama (`llama3.2`)** por los siguientes motivos:

* **Ejecución 100 % local y gratuita:** Permite probar el ciclo completo del protocolo MCP sin depender de cuentas de pago ni claves de API externas.
* **Transparencia del protocolo:** Al implementar el cliente con el SDK oficial , se visualiza explícitamente en consola cómo se descubren las herramientas y cómo el modelo invoca el servidor por transporte **STDIO**.
* **Portabilidad del servidor:** Demuestra que el servidor MCP es agnóstico al modelo; la misma herramienta `tiempo_actual` funciona tanto con un LLM local (Ollama) como con Claude Code sin modificar una sola línea de `server.py`.


## Evidencia de funcionamiento

Captura del agente cliente descubriendo `tiempo_actual` (`tools/list`), consultando el tiempo real en **Granada** y rechazando **París** mediante validación en el servidor:

![Ejecución del agente MCP con Ollama](captura.png)
