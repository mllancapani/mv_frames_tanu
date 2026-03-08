import sys
import os
import shutil
import datetime
from multiprocessing import Process
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time
import json

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from conexion import obtener_conexion

# === CONFIGURACIÓN DE DIRECTORIOS ===
BASE_DIR = Path(r"C:\TanuProject\PythonServer\runs\detect")
#TOWEB_BASE = Path(r"C:\TanuProject\PythonServer\ToWeb")
TOWEB_BASE = Path(r"\\DESKTOP-MM0O6JN\assets\TanuToWeb")


class ImagenHandler(FileSystemEventHandler):
    def __init__(self, carpeta_tanu):
        self.carpeta_tanu = carpeta_tanu
        self.dir_base = BASE_DIR / carpeta_tanu
        self.done_dir = self.dir_base / "DONE"
        self.bkp_dir = self.dir_base / "BKP"
        self.toweb_dir = TOWEB_BASE / carpeta_tanu

        # Crear carpetas si no existen
        self.done_dir.mkdir(exist_ok=True, parents=True)
        self.bkp_dir.mkdir(exist_ok=True, parents=True)
        self.toweb_dir.mkdir(exist_ok=True, parents=True)

        # Procesar archivos existentes al iniciar
        self.procesar_existentes()

    def procesar_existentes(self):
        print(f"[{self.carpeta_tanu}] Procesando archivos existentes...")
        for archivo in self.dir_base.iterdir():
            if archivo.is_file() and archivo.suffix.lower() in [".jpg", ".jpeg", ".png", ".gif", ".bmp"]:
                if "DONE" in archivo.parts or "BKP" in archivo.parts:
                    continue
                self.procesar_archivo(archivo)

    def on_created(self, event):
        if not event.is_directory:
            archivo = Path(event.src_path)
            if "DONE" in archivo.parts or "BKP" in archivo.parts:
                return
            if archivo.suffix.lower() in [".jpg", ".jpeg", ".png", ".gif", ".bmp"]:
                # Esperar un poco para asegurar que la copia/transferencia terminó
                time.sleep(0.3)
                self.procesar_archivo(archivo)

    def limpiar_toweb(self):
        """Elimina todos los archivos dentro de la carpeta ToWeb de esta cámara."""
        try:
            for f in self.toweb_dir.iterdir():
                if f.is_file():
                    try:
                        f.unlink()
                    except Exception as e:
                        print(f"[{self.carpeta_tanu}] No se pudo eliminar {f}: {e}")
        except Exception as e:
            print(f"[{self.carpeta_tanu}] Error limpiando ToWeb: {e}")

    def procesar_archivo(self, archivo):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        nuevo_nombre = f"{self.carpeta_tanu}_{timestamp}{archivo.suffix.lower()}"
        destino_done = self.done_dir / nuevo_nombre
        destino_bkp = self.bkp_dir / archivo.name

        try:
            # Mover imagen original a BKP
            shutil.move(str(archivo), destino_bkp)

            # Copiar imagen a DONE con nombre nuevo
            shutil.copy2(destino_bkp, destino_done)
            print(f"[{self.carpeta_tanu}] BKP: {archivo.name} → {destino_bkp}")
            print(f"[{self.carpeta_tanu}] DONE: {destino_done.name} creado")

            # === Buscar archivo JSON asociado (misma base de nombre) ===
            json_path = archivo.with_suffix('.json')
            destino_json_done = None
            if json_path.exists():
                try:
                    destino_json_bkp = self.bkp_dir / json_path.name
                    shutil.move(str(json_path), destino_json_bkp)
                    print(f"[{self.carpeta_tanu}] JSON movido a BKP: {destino_json_bkp}")

                    # Leer contenido y escribir en DONE con timestamp igual al de la imagen
                    with open(destino_json_bkp, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    nuevo_nombre_json = f"{self.carpeta_tanu}_{timestamp}.json"
                    destino_json_done = self.done_dir / nuevo_nombre_json
                    with open(destino_json_done, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    print(f"[{self.carpeta_tanu}] JSON copiado a DONE: {destino_json_done.name}")

                    # Mostrar su contenido en consola
                    print(f"[{self.carpeta_tanu}] JSON encontrado: {destino_json_bkp.name}")
                    print(json.dumps(data, indent=2, ensure_ascii=False))

                except Exception as e:
                    print(f"[{self.carpeta_tanu}] Error procesando JSON {json_path.name}: {e}")
            else:
                print(f"[{self.carpeta_tanu}] No se encontró JSON para {archivo.name}")

            # === LIMPIAR ToWeb y copiar solo la última imagen + JSON ===
            try:
                # 1) Limpiar carpeta ToWeb (quitar archivos anteriores)
                self.limpiar_toweb()

                # 2) Copiar imagen con nombre fijo "ultima" + su extensión original
                nombre_ultima_img = f"ultima{destino_done.suffix.lower()}"  # e.g. ultima.jpg
                destino_toweb_img = self.toweb_dir / nombre_ultima_img
                shutil.copy2(destino_done, destino_toweb_img)
                print(f"[{self.carpeta_tanu}] ToWeb actualizado con imagen: {destino_toweb_img.name}")

                # 3) Si hay JSON procesado, copiarlo como "ultima.json"
                if destino_json_done and destino_json_done.exists():
                    destino_toweb_json = self.toweb_dir / "ultima.json"
                    shutil.copy2(destino_json_done, destino_toweb_json)
                    print(f"[{self.carpeta_tanu}] ToWeb actualizado con JSON: {destino_toweb_json.name}")
                else:
                    # Si no había JSON, no crear archivo JSON en ToWeb
                    print(f"[{self.carpeta_tanu}] No se copió JSON a ToWeb (no existe).")

            except Exception as e:
                print(f"[{self.carpeta_tanu}] Error actualizando ToWeb: {e}")

        except Exception as e:
            print(f"[{self.carpeta_tanu}] Error procesando {archivo.name}: {e}")

def monitorizar_directorio(carpeta_tanu):
    dir_path = BASE_DIR / carpeta_tanu
    if not dir_path.exists() or not dir_path.is_dir():
        return

    print(f"[{carpeta_tanu}] Monitoreando: {dir_path}")
    event_handler = ImagenHandler(carpeta_tanu)
    observer = Observer()
    observer.schedule(event_handler, str(dir_path), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

def monitor_global():
    procesos = {}
    print("=== Iniciando monitor global ===")
    while True:
        conexion = obtener_conexion()
        carpetas_bd = []
        if conexion:
            cursor = conexion.cursor()
            try:
                cursor.execute("SELECT directorio FROM base_tanu")
                resultados = cursor.fetchall()
                carpetas_bd = [fila[0] for fila in resultados]
            except Exception as e:
                print("Error consultando BD:", e)
            finally:
                cursor.close()
                conexion.close()

        # Crear proceso por cada carpeta detectada
        for carpeta in carpetas_bd:
            dir_path = BASE_DIR / carpeta
            if carpeta not in procesos and dir_path.exists() and dir_path.is_dir():
                p = Process(target=monitorizar_directorio, args=(carpeta,))
                p.start()
                procesos[carpeta] = p

        # Limpiar procesos que hayan terminado
        carpetas_finalizadas = [c for c, p in procesos.items() if not p.is_alive()]
        for c in carpetas_finalizadas:
            procesos.pop(c)

        time.sleep(1)  # Revisión periódica

if __name__ == "__main__":
    monitor_global()
