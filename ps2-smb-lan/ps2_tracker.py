import subprocess
import time 
import os
import json
import re
import struct

from datetime import datetime
from pypresence import Presence

#======= Configuración de la aplicación======#
CLIENT_ID = "1587658994393161876" 
SMB_FOLDER =r"D:\PS2SMB"
POLL_INTERVAL = 5  # Segundos entre cada revisión
STATS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps2_stats.json")
_aviso_smb = False

def limpiar_nombre_juego (ruta):
    nombre = os.path.basename(ruta)
    # Quita extensión .iso / .ISO
    nombre = re.sub(r'\.iso$', '', nombre, flags=re.IGNORECASE)
    # Quita códigos tipo SLUS_212.40. o SCES_512.34.
    nombre = re.sub(r'^[A-Z]{4}_\d{3}\.\d{2}\.', '', nombre)
    # Reemplaza guiones bajos por espacios
    nombre = nombre.replace('_', ' ').strip()
    return nombre

def extraer_codigo_desde_iso(ruta):
    """Lee SYSTEM.CNF (o los primeros MB en binario) de una ISO de PS2 para extraer su código."""
    patron = re.compile(rb'BOOT2\s*=\s*cdrom0:[\\/]?([A-Z]{4}_\d{3}\.\d{2})', re.IGNORECASE)
    sector_size = 2048
    try:
        if not os.path.isfile(ruta):
            return None
        with open(ruta, "rb") as f:
            # 1) Intento rápido vía ISO-9660 (Primary Volume Descriptor -> raíz -> SYSTEM.CNF)
            f.seek(16 * sector_size)
            pvd = f.read(sector_size)
            if len(pvd) == sector_size and pvd[0:6] == b"\x01CD001":
                root_lba = struct.unpack_from("<I", pvd, 156 + 2)[0]
                root_size = min(struct.unpack_from("<I", pvd, 156 + 10)[0], 1024 * 1024)
                f.seek(root_lba * sector_size)
                root_data = f.read(root_size)
                pos = 0
                while pos < len(root_data):
                    rec_len = root_data[pos]
                    if rec_len == 0:
                        pos = ((pos // sector_size) + 1) * sector_size
                        continue
                    if pos + 33 > len(root_data) or pos + rec_len > len(root_data):
                        break
                    name_len = root_data[pos + 32]
                    if pos + 33 + name_len <= len(root_data):
                        entry_name = root_data[pos + 33 : pos + 33 + name_len].decode("ascii", errors="ignore")
                        if entry_name.split(";")[0].upper() == "SYSTEM.CNF":
                            cnf_lba = struct.unpack_from("<I", root_data, pos + 2)[0]
                            cnf_size = min(struct.unpack_from("<I", root_data, pos + 10)[0], 65536)
                            f.seek(cnf_lba * sector_size)
                            cnf_data = f.read(cnf_size)
                            match = patron.search(cnf_data)
                            if match:
                                return match.group(1).decode("ascii").upper().replace("_", "-").replace(".", "")
                    pos += rec_len

            # 2) Respaldo: buscar BOOT2 en los primeros 5 MB en binario
            f.seek(0)
            muestra = f.read(5 * 1024 * 1024)
            match = patron.search(muestra)
            if match:
                return match.group(1).decode("ascii").upper().replace("_", "-").replace(".", "")
    except Exception:
        pass
    return None

def extraer_codigo_juego(ruta):
    nombre = os.path.basename(ruta)
    match = re.search(r'([A-Z]{4}_\d{3}\.\d{2})', nombre, re.IGNORECASE)
    if match:
        return match.group(1).upper().replace("_", "-").replace(".", "")
    return extraer_codigo_desde_iso(ruta)

def obtener_iso_activa(): 
    r"""Consulta a Windows qué archivo de D:\PS2SMB tiene abierto la PS2 por SMB."""
    global _aviso_smb
    try:
        resultado = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-SmbOpenFile | Select-Object -ExpandProperty Path"
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            errors="ignore"
        )
        _aviso_smb = False
        for linea in resultado.splitlines():
            ruta = linea.strip()
            if SMB_FOLDER.lower() in ruta.lower() and ruta.lower().endswith(".iso"):
                return ruta
    except subprocess.CalledProcessError:
        if not _aviso_smb:
            print("[Tracker] No se pudo ejecutar 'Get-SmbOpenFile'. Ejecuta la terminal como Administrador.")
            _aviso_smb = True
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
                    codigo = extraer_codigo_juego(iso)
                    imagen_juego = (
                        f"https://raw.githubusercontent.com/xlenore/ps2-covers/main/covers/default/{codigo}.jpg"
                        if codigo else "ps2_logo"
                    )
                    try:
                        rpc.update(
                            state=juego_actual,
                            details="En PlayStation 2 (SMB)",
                            start=int(inicio_sesion),
                            large_image=imagen_juego,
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
