# utils/tarea_principal.py

import sys
import os
import requests

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from conexion import obtener_conexion

API_KEY = "f3a5e531d56e659d1bd08d7f4f44cc41"  # ← reemplaza con tu API Key real

def obtener_clima(lat, lon):
    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        response = requests.get(url)
        data = response.json()

        temperatura = data['main']['temp']
        viento = data['wind']['speed']
        humedad = data['main']['humidity']

        return temperatura, viento, humedad
    except Exception as e:
        print("Error al obtener clima:", e)
        return None, None, None

def obtener_clientes():
    conexion = obtener_conexion()
    if conexion:
        cursor = conexion.cursor()
        try:
            cursor.execute("SELECT tanu_id, cod_tanu, lat, lng FROM base_tanu")
            resultados = cursor.fetchall()
            for fila in resultados:
                tanu_id, cod_tanu, lat, lng = fila
                print(f"ID: {tanu_id}, Código: {cod_tanu}, LAT: {lat}, LNG: {lng}")

                temperatura, viento, humedad = obtener_clima(lat, lng)

                print(f"  🌡️ Temperatura: {temperatura} °C")
                print(f"  💨 Viento: {viento} m/s")
                print(f"  💧 Humedad: {humedad} %")
                print("----")

                # Guardar en la tabla tanu_registro_actual
                if None not in (temperatura, viento, humedad):
                    cursor.execute("""
                        INSERT INTO tanu_registro_actual (tanu_id, temperatura, humedad, viento, fecha_hora)
                        VALUES (%s, %s, %s, %s, NOW())
                        ON DUPLICATE KEY UPDATE
                            temperatura = VALUES(temperatura),
                            humedad = VALUES(humedad),
                            viento = VALUES(viento),
                            fecha_hora = NOW()
                    """, (tanu_id, temperatura, humedad, viento))
                    conexion.commit()

        except Exception as e:
            print("Error al ejecutar la consulta:", e)
        finally:
            cursor.close()
            conexion.close()


if __name__ == "__main__":
    obtener_clientes()
