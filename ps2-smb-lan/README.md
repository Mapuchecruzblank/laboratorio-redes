# Configuración de Servidor SMB para PlayStation 2

Este documento detalla los pasos necesarios para conectar una consola PlayStation 2 directamente a un PC mediante un cable de red (RJ45) y cargar juegos a través de la red local utilizando el protocolo SMB. También documenta `ps2_tracker.py`, un script en Python para detectar el juego activo en la PS2, mostrarlo en **Discord Rich Presence** y registrar estadísticas de uso en JSON.

## Archivos en esta carpeta

* `README.md` — Guía de configuración de red SMB para PlayStation 2 y documentación de uso del tracker.
* `ps2_tracker.py` — Script en Python que monitorea archivos `.iso` abiertos por SMB, actualiza Discord Rich Presence y guarda el historial de sesiones en `ps2_stats.json`.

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

## Tracker de juegos y Discord Rich Presence (`ps2_tracker.py`)

El script consulta periódicamente en Windows qué archivo `.iso` dentro de `D:\PS2SMB` mantiene abierto la PS2 mediante SMB, limpia el nombre del juego, actualiza el estado en Discord y guarda cada sesión en un archivo JSON.

### Requisitos

* **Windows** (utiliza el comando `net file` con codificación `cp850`).
* **Python 3**.
* Dependencia externa: `pypresence`.
* **Permisos de Administrador** al ejecutar la terminal (obligatorio para que `net file` pueda listar archivos abiertos por SMB).
* **Discord** abierto en el PC si deseas mostrar el estado en Rich Presence.
* *(Opcional)* Para que se muestre el icono, debe existir una imagen llamada `ps2_logo` cargada en los *Rich Presence Assets* de la aplicación asociada al `CLIENT_ID` en el Discord Developer Portal.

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
* **`obtener_iso_activa()`**: ejecuta `net file` para detectar qué `.iso` dentro de `SMB_FOLDER` está abierta por la consola. Si la terminal no tiene permisos de Administrador, muestra un aviso único en consola.
* **`guardar_sesion(juego, inicio_ts, fin_ts)`**: agrega la sesión a `ps2_stats.json` cuando la duración es de al menos **15 segundos** (ignora lecturas accidentales más cortas).
* **`main()`**: conecta con Discord Rich Presence, ejecuta el bucle de monitoreo cada `POLL_INTERVAL` segundos y gestiona cambios de juego, cierre de juego y salida segura con `Ctrl+C`.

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

* Si se ejecuta sin permisos de Administrador, `net file` devuelve error de acceso y no podrá detectar juegos abiertos.
* En rutas muy largas, la salida tabular de `net file` en Windows puede truncar parte de la ruta; si deja de verse `SMB_FOLDER` o la extensión `.iso`, el script no podrá coincidir con esa línea.
* Si Discord se inicia después de abrir el script, reinicia `ps2_tracker.py` para establecer la conexión de Rich Presence.
* Se ignoran sesiones menores a 15 segundos para evitar registros accidentales al navegar por OPL.
