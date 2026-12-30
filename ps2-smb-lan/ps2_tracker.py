import subprocess
import time 
import os
import json
import re

from datetime import datetime
from pypresence import Presence

#======= Configuración de la aplicación======#
CLIENT_ID = "1587658994393161876" 
SMB_FOLDER =r"D:\PS2SMB"
POLL_INTERVAL = 5  # Segundos entre cada revisión
STATS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps2_stats.json")
_aviso_net_file = False

def limpiar_nombre_juego (ruta):
    nombre = os.path.basename(ruta)
    # Quita extensión .iso / .ISO
    nombre = re.sub(r'\.iso$', '', nombre, flags=re.IGNORECASE)
    # Quita códigos tipo SLUS_212.40. o SCES_512.34.
    nombre = re.sub(r'^[A-Z]{4}_\d{3}\.\d{2}\.', '', nombre)
    # Reemplaza guiones bajos por espacios
    nombre = nombre.replace('_', ' ').strip()
    return nombre

def obtener_iso_activa(): 
    r"""Consulta a Windows qué archivo de D:\PS2SMB tiene abierto la PS2 por SMB."""
    global _aviso_net_file
    try:
        resultado = subprocess.check_output(
            ["net", "file"],
            text=True,
            stderr=subprocess.DEVNULL,
            encoding="cp850",
            errors="ignore"
        )
        _aviso_net_file = False
        for linea in resultado.splitlines():
            if SMB_FOLDER.lower() in linea.lower() and ".iso" in linea.lower():
                # Extrae la ruta completa desde D:\PS2SMB hasta .iso
                match = re.search(r'([A-Z]:\\.+?\.iso)', linea, re.IGNORECASE)
                if match:
                    return match.group(1)
    except subprocess.CalledProcessError:
        if not _aviso_net_file:
            print("[Tracker] No se pudo ejecutar 'net file'. Ejecuta la terminal como Administrador.")
            _aviso_net_file = True
    except Exception:
        pass
    return None

def guardar_sesion(juego, inicio_ts, fin_ts):
    duracion_seg = int(fin_ts - inicio_ts)
    if duracion_seg < 15:  # Ignora lecturas accidentales menores a 15 seg
        return

    datos = []
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            try:
                datos = json.load(f)
            except json.JSONDecodeError:
                datos = []

    datos.append({
        "juego": juego,
        "inicio": datetime.fromtimestamp(inicio_ts).isoformat(),
        "fin": datetime.fromtimestamp(fin_ts).isoformat(),
        "duracion_segundos": duracion_seg
    })

    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
    print(f"[JSON] Sesión guardada: {juego} ({duracion_seg} s)")

def main():
    rpc = None
    try:
        rpc = Presence(CLIENT_ID)
        rpc.connect()
        print("[Discord] Conectado a Discord Rich Presence.")
    except Exception as e:
        print(f"[Discord] No se pudo conectar (¿Discord está abierto?): {e}")

    juego_actual = None
    inicio_sesion = None

    print(f"[Tracker] Monitoreando {SMB_FOLDER} por SMB... (Ctrl+C para salir)")

    try:
        while True:
            iso = obtener_iso_activa()
            juego_detectado = limpiar_nombre_juego(iso) if iso else None

            # Caso 1: Empezó un juego nuevo
            if juego_detectado and juego_detectado != juego_actual:
                if juego_actual and inicio_sesion:
                    guardar_sesion(juego_actual, inicio_sesion, time.time())

                juego_actual = juego_detectado
                inicio_sesion = time.time()
                print(f"[PS2] Jugando ahora: {juego_actual}")

                if rpc:
                    try:
                        rpc.update(
                            state=juego_actual,
                            details="En PlayStation 2 (SMB)",
                            start=int(inicio_sesion),
                            large_image="ps2_logo",
                            large_text="PS2 Slim + OPL"
                        )
                    except Exception as e:
                        print(f"[Discord] Error al actualizar estado: {e}")

            # Caso 2: Se cerró el juego o la PS2 dejó de leer la ISO
            elif not juego_detectado and juego_actual:
                guardar_sesion(juego_actual, inicio_sesion, time.time())
                juego_actual = None
                inicio_sesion = None
                print("[PS2] Sin juego activo.")

                if rpc:
                    try:
                        rpc.clear()
                    except Exception:
                        pass

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("\n[Tracker] Deteniendo...")
        if juego_actual and inicio_sesion:
            guardar_sesion(juego_actual, inicio_sesion, time.time())
        if rpc:
            try:
                rpc.close()
            except Exception:
                pass

if __name__ == "__main__":
    main()
