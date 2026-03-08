import sys
import os
import datetime
from multiprocessing import Process
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time
import json
import shutil

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from conexion import obtener_conexion

BASE_DIR = Path(r"C:\TanuProject\PythonServer\runs\detect")
TOWEB_BASE = Path(r"\\DESKTOP-MM0O6JN\assets\TanuToWeb")

IMG_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}


def archivo_esta_listo(path, intentos=5, espera=0.05):
    """Verifica que el archivo haya terminado de copiarse antes de procesarlo."""
    tamaño_anterior = -1
    for _ in range(intentos):
        if not path.exists():
            return False
        tamaño_actual = path.stat().st_size
        if tamaño_actual == tamaño_anterior:
            return True
        tamaño_anterior = tamaño_actual
        time.sleep(espera)
    return False


class ImagenHandler(FileSystemEventHandler):
    def __init__(self, carpeta_tanu):
        self.carpeta_tanu = carpeta_tanu
        self.dir_base = BASE_DIR / carpeta_tanu
        self.toweb_dir = TOWEB_BASE / carpeta_tanu
        self.toweb_dir.mkdir(exist_ok=True, parents=True)

        self.ultima_img = self.toweb_dir / "ultima.jpg"
        self.ultima_json = self.toweb_dir / "ultima.json"

        self.procesar_existentes()

    def procesar_existentes(self):
        for archivo in self.dir_base.iterdir():
            if archivo.is_file() and archivo.suffix.lower() in IMG_EXTS:
                self.procesar_archivo(archivo)

    def on_created(self, event):
        if not event.is_directory:
            archivo = Path(event.src_path)
            if archivo.suffix.lower() in IMG_EXTS:
                if archivo_esta_listo(archivo):
                    self.procesar_archivo(archivo)

    def procesar_archivo(self, archivo):
        """Copia imagen y JSON a ToWeb, eliminando los originales."""
        try:
            # Copiar imagen directamente (más rápido que copy2)
            destino_img = self.toweb_dir / f"ultima{archivo.suffix.lower()}"
            shutil.copyfile(archivo, destino_img)

            # Eliminar la imagen original
            archivo.unlink(missing_ok=True)

            # Procesar JSON si existe
            json_path = archivo.with_suffix('.json')
            if json_path.exists():
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                with open(self.ultima_json, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                json_path.unlink(missing_ok=True)

            # Limpiar imágenes viejas en ToWeb (solo mantener una)
            for f in self.toweb_dir.iterdir():
                if f.is_file() and f.name.startswith("ultima") and f != destino_img and f != self.ultima_json:
                    f.unlink(missing_ok=True)

        except Exception as e:
            print(f"[{self.carpeta_tanu}] Error procesando {archivo.name}: {e}")


def monitorizar_directorio(carpeta_tanu):
    dir_path = BASE_DIR / carpeta_tanu
    if not dir_path.exists() or not dir_path.is_dir():
        return

    print(f"[{carpeta_tanu}] Monitoreando: {dir_path}")
    event_handler = ImagenHandler(carpeta_tanu)
    observer = Observer(timeout=0.1)  # reacción más rápida
    observer.schedule(event_handler, str(dir_path), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(0.2)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


def monitor_global():
    procesos = {}
    print("=== Iniciando monitor global optimizado ===")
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

        for carpeta in carpetas_bd:
            dir_path = BASE_DIR / carpeta
            if carpeta not in procesos and dir_path.exists() and dir_path.is_dir():
                p = Process(target=monitorizar_directorio, args=(carpeta,), daemon=True)
                p.start()
                procesos[carpeta] = p

        # Limpieza de procesos terminados
        procesos = {c: p for c, p in procesos.items() if p.is_alive()}
        time.sleep(1)


if __name__ == "__main__":
    monitor_global()
