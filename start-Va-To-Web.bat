@echo off
REM Cambiar al directorio del entorno virtual
cd /d "C:\Python\env\Scripts\Scripts"

REM Activar el entorno virtual
call activate

REM Cambiar al directorio archivo py
cd /d "C:\Python\Scripts\utils"

REM Ejecutar el script Python
python "VA_to_Web.py"