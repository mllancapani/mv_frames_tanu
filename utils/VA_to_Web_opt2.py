import sys
import os
import time
import json
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from conexion import obtener_conexion

BASE_DIR = Path(r"C:\TanuProject\PythonServer\runs\detect")
TOWEB_BASE = Path(r"\\DESKTOP-MM0O6JN\assets\TanuToWeb")
IMG_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}


def archivo_esta_listo(path, intentos=4, espera=0.05):
    """Verifica que el archivo esté completamente escrito."""
    size_prev = -1
    for _ in range(intentos):
        if not path.exists():
            return False
        size = path.stat().st_size
        if size == size_prev:
            return True
        size_prev = size
        time.sleep(espera)
    return False


class ImagenHandler(FileSystemEventHandler):
    def __init__(self, carpeta_tanu, executor):
        self.carpeta_tanu = carpeta_tanu
        self.dir_base = BASE_DIR / carpeta_tanu
        self.toweb_dir = TOWEB_BASE / carpeta_tanu
        self.executor = executor
        self.pending = set()
        self.toweb_dir.mkdir(exist_ok=True, parents=True)
        self.ultima_json = self.toweb_dir / "ultima.json"

        # Procesar imágenes existentes al iniciar
        for archivo in self.dir_base.iterdir():
            if archivo.suffix.lower() in IMG_EXTS:
                self.executor.submit(self.procesar_archivo, archivo)

    def on_created(self, event):
        if event.is_directory:
            return
        archivo = Path(event.src_path)
        if archivo.suffix.lower() in IMG_EXTS:
            if archivo.name not in self.pending:
                self.pending.add(archivo.name)
                self.executor.submit(self.procesar_archivo, archivo)

    def procesar_archivo(self, archivo):
        """Procesa un archivo nuevo, moviéndolo directamente a ToWeb."""
        try:
            if not archivo_esta_listo(archivo):
                self.pending.discard(archivo.name)
                return

            destino = self.toweb_dir / f"ultima{archivo.suffix.lower()}"
            shutil.copyfile(archivo, destino)
            archivo.unlink(missing_ok=True)

            # Procesar JSON asociado
            json_path = archivo.with_suffix('.json')
            if json_path.exists():
                with open(json_path, 'r', encoding='utf-8') as f:
                    contenido = f.read()
                with open(self.ultima_json, 'w', encoding='utf-8') as f:
                    f.write(contenido)
                json_path.unlink(missing_ok=True)

            # Mantener solo el último archivo
            for f in self.toweb_dir.iterdir():
                if f.is_file() and f != destino and f != self.ultima_json:
                    f.unlink(missing_ok=True)

        except Exception as e:
            print(f"[{self.carpeta_tanu}] Error: {e}")
        finally:
            self.pending.discard(archivo.name)


def monitorizar_directorio(carpeta_tanu):
    dir_path = BASE_DIR / carpeta_tanu
    if not dir_path.exists():
        return

    executor = ThreadPoolExecutor(max_workers=3)
    handler = ImagenHandler(carpeta_tanu, executor)
    observer = Observer(timeout=0.05)
    observer.schedule(handler, str(dir_path), recursive=False)
    observer.start()
    print(f"[{carpeta_tanu}] Monitoreando {dir_path}")

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        observer.stop()
    finally:
        observer.join()
        executor.shutdown(wait=False)


def monitor_global():
    procesos = {}
    print("=== Monitor global optimizado (multi-thread) ===")

    while True:
        carpetas_bd = []
        conexion = obtener_conexion()
        if conexion:
            try:
                cursor = conexion.cursor()
                cursor.execute("SELECT directorio FROM base_tanu")
                carpetas_bd = [row[0] for row in cursor.fetchall()]
            except Exception as e:
                print("Error BD:", e)
            finally:
                cursor.close()
                conexion.close()

        # Iniciar monitores nuevos
        for carpeta in carpetas_bd:
            if carpeta not in procesos:
                p = ThreadPoolExecutor(max_workers=1)
                p.submit(monitorizar_directorio, carpeta)
                procesos[carpeta] = p

        time.sleep(1)


if __name__ == "__main__":
    monitor_global()
