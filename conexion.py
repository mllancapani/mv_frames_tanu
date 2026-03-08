# conexion.py
import mysql.connector

def obtener_conexion():
    try:
        conexion = mysql.connector.connect(
            host="192.168.1.88",
            user="tanu",
            password="Tanu.2025",
            database="tanu"
        )
        return conexion
    except Exception as e:
        print("Error al conectar a MySQL:", e)
        return None
