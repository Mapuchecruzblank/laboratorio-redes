import subprocess
import time 
import os
import json

from datetime import datetime
from pypresence import Presence

#======= Configuración de la aplicación======#
CLIENT_ID = "1587658994393161876" 
SMB_FOLDER =r"D:\PS2SMB"
POLL_INTERVAL = 5  # Segundos entre cada revisión
STATS_FILE = "ps2_stats.json"

def limpiar_nombre_juego (ruta):
    nombre = os.path.basename(ruta)
    # Quita extensión .iso / .ISO
    nombre = re.sub(r'\.iso$', '', nombre, flags=re.IGNORECASE)
    # Quita códigos tipo SLUS_212.40. o SCES_512.34.
    nombre = re.sub(r'^[A-Z]{4}_\d{3}\.\d{2}\.', '', nombre)
    # Reemplaza guiones bajos por espacios
    nombre = nombre.replace('_', ' ').strip()
    return nombre