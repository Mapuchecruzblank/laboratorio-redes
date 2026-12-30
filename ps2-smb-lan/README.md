# Configuración de Servidor SMB para PlayStation 2

Este documento detalla los pasos necesarios para conectar una consola PlayStation 2 directamente a un PC mediante un cable de red (RJ45) y cargar juegos a través de la red local utilizando el protocolo SMB con **OPL (Open PS2 Loader)**. También documenta `ps2_tracker.py`, un script en Python para detectar el juego activo en la PS2, mostrarlo en **Discord Rich Presence** y registrar estadísticas de uso en JSON.

## Archivos en esta carpeta

* `README.md` — Guía de configuración de red SMB para PlayStation 2 y documentación de uso del tracker.
* `ps2_tracker.py` — Script en Python que monitorea archivos `.iso` abiertos por SMB, actualiza Discord Rich Presence y guarda el historial de sesiones en `ps2_stats.json`.

## Instrucciones de Configuración SMB

1. **Crear el directorio raíz**
   Crea una carpeta en el almacenamiento de tu PC y nómbrala exactamente `PS2SMB`. Dentro de ella se utilizan las carpetas estándar de OPL (`DVD`, `CD`, `APPS`, `ART`, `CFG`, `CHT`, `LNG`, `THM`, `VMC`).

2. **Configurar permisos de red**
   Haz clic derecho sobre la carpeta, ve a las propiedades de uso compartido y otorga permisos de **Lectura y Escritura** para **Todos**.

3. **Configurar el Firewall**
   Para probar la conexión puedes desactivar temporalmente el Firewall del sistema operativo (o del antivirus). Una vez que funcione, se recomienda volver a activarlo y crear una regla que permita únicamente el tráfico entrante **SMB (TCP 445)** en la red privada/local donde está conectada la PS2.

4. **Desactivar la protección por contraseña**
   En el *Centro de redes y recursos compartidos* de Windows, desactiva el uso compartido con protección por contraseña (o, si prefieres mantenerla activa, utiliza un usuario local dedicado con contraseña configurado en OPL).

5. **Asignar IP estática al PC**
   Configura el adaptador de red Ethernet de tu PC con una dirección IP manual dentro del mismo rango que utilizará la consola:
   * IP del PC (ejemplo): `192.168.1.11`
   * Máscara de subred: `255.255.255.0`

6. **Activar el protocolo SMB 1.0**
   Ingresa a las características opcionales de Windows (*Activar o desactivar las características de Windows*), busca y activa la casilla **Compatibilidad con el protocolo para compartir archivos SMB 1.0/CIFS**. Reinicia el equipo para aplicar los cambios.
   > **Nota de seguridad:** SMB 1.0 es un protocolo antiguo; úsalo únicamente en una red local aislada o en la conexión directa por cable RJ45 entre el PC y la PS2.

7. **Conexión física**
   Conecta la PlayStation 2 directamente al puerto Ethernet del PC utilizando el cable RJ45.

8. **Configurar red en OPL (PS2) y verificar**
   En la consola, abre **OPL → Network Config** y configura los valores para que coincidan con el PC (siguiendo el ejemplo):
   * **IP Address Type**: `Static`
   * **IP Address**: `192.168.1.10` *(misma subred que el PC, distinta IP)*
   * **Mask**: `255.255.255.0`
   * **Gateway**: `192.168.1.11`
   * **SMB Server Address**: `192.168.1.11`
   * **Port**: `445`
   * **Share**: `PS2SMB`
   * **User**: `GUEST` *(o tu usuario local si usas contraseña)*

   Guarda los cambios, inicia el modo ETH/SMB y verifica que aparezca tu catálogo de juegos.

## Tracker de juegos y Discord Rich Presence (`ps2_tracker.py`)

El script consulta periódicamente en Windows qué archivo `.iso` dentro de `D:\PS2SMB` mantiene abierto la PS2 mediante SMB, usando PowerShell (`Get-SmbOpenFile`) para obtener la ruta completa sin recortes. Luego limpia el nombre del juego, obtiene su código real (desde el nombre del archivo o leyendo `SYSTEM.CNF` dentro de la ISO), muestra la **carátula oficial en Discord Rich Presence** y guarda cada sesión en un archivo JSON.

### Requisitos

* **Windows** con **PowerShell** (utiliza `Get-SmbOpenFile | Select-Object -ExpandProperty Path` con codificación `utf-8`).
* **Python 3** (usa solo librería estándar + `pypresence`).
* Dependencia externa: `pypresence`.
* **Permisos de Administrador** al ejecutar la terminal (obligatorio para que `Get-SmbOpenFile` pueda consultar archivos abiertos por SMB).
* **Discord** abierto en el PC si deseas mostrar el estado en Rich Presence.
* *(Opcional)* Si alguna ISO no tiene código reconocible ni en el nombre ni en `SYSTEM.CNF`, usa el asset de respaldo `ps2_logo` (configurado en *Rich Presence Assets* del Discord Developer Portal).

### Instalación y uso

1. Instala la dependencia:

```powershell
pip install pypresence
```

2. Abre **PowerShell** o **Símbolo del sistema (CMD)** como **Administrador**.

3. Ejecuta el script:

```powershell
python D:\PS2SMB\ps2_tracker.py
```

Para detenerlo y guardar la sesión en curso, presiona `Ctrl+C`.

### Configuración

En `ps2_tracker.py` puedes ajustar estas constantes según tu entorno:

| Constante | Descripción | Valor actual |
| :--- | :--- | :--- |
| `CLIENT_ID` | ID de la aplicación de Discord para Rich Presence | `"1587658994393161876"` |
| `SMB_FOLDER` | Ruta local de la carpeta compartida de PS2 | `r"D:\PS2SMB"` |
| `POLL_INTERVAL` | Intervalo de revisión en segundos | `5` |
| `STATS_FILE` | Archivo de salida para estadísticas (junto al script) | `ps2_stats.json` |

### Funciones principales

* **`limpiar_nombre_juego(ruta)`**: obtiene el nombre base del archivo, elimina la extensión `.iso`/`.ISO`, remueve códigos de catálogo de PS2 (por ejemplo `SLUS_212.40.` o `SCES_512.34.`) y reemplaza los guiones bajos (`_`) por espacios.
* **`extraer_codigo_desde_iso(ruta)`**: lee el descriptor **ISO-9660** (sector 16) para localizar `SYSTEM.CNF` en el directorio raíz (compatible incluso con ISOs DVD-9 > 4 GB) y extrae el código de la línea `BOOT2 = cdrom0:\...`. Si no lo encuentra por ISO-9660, hace un respaldo escaneando los primeros **5 MB** en binario.
* **`extraer_codigo_juego(ruta)`**: primero intenta extraer el código desde el nombre del archivo (`r'([A-Z]{4}_\d{3}\.\d{2})'`), lo convierte al formato `SLUS-21240` y, si no está en el nombre, llama a `extraer_codigo_desde_iso(ruta)`.
* **`obtener_iso_activa()`**: ejecuta `powershell -NoProfile -Command "Get-SmbOpenFile | Select-Object -ExpandProperty Path"` para obtener la ruta completa de cada archivo abierto por SMB y devuelve la primera ruta que contenga `SMB_FOLDER` y termine en `.iso` (sin distinguir mayúsculas/minúsculas). Reemplaza a `net file` para evitar rutas truncadas (`D:\PS2SMB\...`). Si la terminal no tiene permisos de Administrador, muestra un aviso único en consola.
* **`guardar_sesion(juego, inicio_ts, fin_ts)`**: agrega la sesión a `ps2_stats.json` cuando la duración es de al menos **15 segundos** (ignora lecturas accidentales más cortas).
* **`main()`**: conecta con Discord Rich Presence, ejecuta el bucle de monitoreo cada `POLL_INTERVAL` segundos, arma la URL de la carátula oficial (`https://raw.githubusercontent.com/xlenore/ps2-covers/main/covers/default/{codigo}.jpg`, con respaldo `"ps2_logo"`) y gestiona cambios de juego, cierre de juego y salida segura con `Ctrl+C`.

### Formato de `ps2_stats.json`

Cada sesión registrada se guarda en una lista JSON con la siguiente estructura (el archivo se crea junto a `ps2_tracker.py` incluso si la terminal se abrió desde `C:\Windows\System32`):

```json
[
  {
    "juego": "God of War",
    "inicio": "2026-12-30T00:05:10.123456",
    "fin": "2026-12-30T00:42:35.654321",
    "duracion_segundos": 2245
  }
]
```

### Notas y limitaciones conocidas

* Si se ejecuta sin permisos de Administrador, `Get-SmbOpenFile` falla y no podrá detectar juegos abiertos (el script muestra un aviso único en consola).
* El uso de `Get-SmbOpenFile` reemplaza a `net file` y resuelve el problema de rutas recortadas en nombres largos.
* Si Discord se inicia después de abrir el script, reinicia `ps2_tracker.py` para establecer la conexión de Rich Presence.
* Se ignoran sesiones menores a 15 segundos para evitar registros accidentales al navegar por OPL.
* Las carátulas oficiales se cargan directamente desde `xlenore/ps2-covers` usando el código real del juego (`SLUS-XXXXX`, `SCUS-XXXXX`, `SLES-XXXXX`, `SCES-XXXXX`, etc.); para mods o códigos sin portada en ese repositorio, Discord simplemente omite la imagen.
* `ps2_stats.json` es un archivo local de estadísticas generado en tiempo de ejecución junto al script.
