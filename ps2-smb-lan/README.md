# Configuración de Servidor SMB para PlayStation 2

Este documento detalla los pasos necesarios para conectar una consola PlayStation 2 directamente a un PC mediante un cable de red (RJ45) y cargar juegos a través de la red local utilizando el protocolo SMB. También documenta el script en desarrollo `ps2_tracker.py` para el seguimiento de juegos y la integración con Discord Rich Presence.

## Archivos en esta carpeta

* `README.md` — Guía de configuración de red SMB para PlayStation 2 y documentación del script.
* `ps2_tracker.py` — Script en Python (en desarrollo) orientado al monitoreo de juegos en la carpeta SMB y estadísticas con Discord Rich Presence.

## Instrucciones de Configuración SMB

1. **Crear el directorio raíz**
   Crea una carpeta en el almacenamiento de tu PC y nómbrala exactamente `PS2SMB`.

2. **Configurar permisos de red**
   Haz clic derecho sobre la carpeta, ve a las propiedades de uso compartido y otorga permisos de "Lectura y Escritura" para "Todos".

3. **Desactivar el Firewall**
   Desactiva temporalmente el Firewall del sistema operativo (o del antivirus) para evitar que bloquee la solicitud de conexión entrante desde la consola.

4. **Desactivar la protección por contraseña**
   En el Centro de redes y recursos compartidos del sistema, selecciona la opción para desactivar el uso compartido con protección por contraseña.

5. **Asignar IP estática al PC**
   Configura el adaptador de red de tu PC con una dirección IP manual dentro del mismo rango que utilizará la consola.
   * Ejemplo de IP: `192.168.1.11`
   * Máscara de subred: Por defecto (usualmente `255.255.255.0`)

6. **Activar el protocolo SMB 1.0**
   Ingresa a las características opcionales del sistema, busca y activa la casilla "Compatibilidad con el protocolo para compartir archivos SMB 1.0/CIFS". Reinicia el equipo para aplicar los cambios de red.

7. **Conexión física**
   Conecta la PlayStation 2 directamente al puerto Ethernet del PC utilizando el cable RJ45.

8. **Verificación de conexión**
   Enciende la consola, inicia el gestor de juegos y verifica que la conexión de red se haya establecido correctamente para mostrar el catálogo alojado en el PC.

## Script `ps2_tracker.py` (En desarrollo)

Este script está pensado para monitorear la carpeta compartida `PS2SMB`, registrar estadísticas de juego en `ps2_stats.json` y mostrar el estado en Discord mediante **Discord Rich Presence** (`pypresence`).

### Requisitos

* Python 3
* Dependencia externa:

```bash
pip install pypresence
```

### Configuración actual

En `ps2_tracker.py` se definen los siguientes parámetros base:

| Constante | Descripción | Valor actual |
| :--- | :--- | :--- |
| `CLIENT_ID` | ID de la aplicación de Discord para Rich Presence | `"1587658994393161876"` |
| `SMB_FOLDER` | Ruta local de la carpeta compartida de PS2 | `r"D:\PS2SMB"` |
| `POLL_INTERVAL` | Intervalo de revisión en segundos | `5` |
| `STATS_FILE` | Archivo de salida para estadísticas | `"ps2_stats.json"` |

### Funcionalidad implementada

* **`limpiar_nombre_juego(ruta)`**: extrae el nombre base del archivo ISO, elimina la extensión `.iso`/`.ISO`, remueve códigos de región/catálogo de PS2 (por ejemplo `SLUS_212.40.` o `SCES_512.34.`) y reemplaza los guiones bajos (`_`) por espacios.

### Estado actual y pendientes

El archivo se encuentra en una etapa inicial (WIP):

* Falta agregar `import re` al inicio del script, ya que `limpiar_nombre_juego` utiliza `re.sub(...)`.
* Falta implementar el bucle principal de detección de archivos abiertos en la carpeta SMB, el guardado de estadísticas en `ps2_stats.json` y la conexión/actualización con `pypresence.Presence`.
