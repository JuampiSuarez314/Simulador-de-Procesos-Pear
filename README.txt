======================================================
         Grupo PEAR - SIMULADOR
======================================================

Este directorio contiene el proyecto final integrador correspondiente a la asignatura de **Sistemas Operativos** 
de Segundo Año de la carrera de Ingeniería en Sistemas de Información.

El mismo representa un simulador de asignación de memoria y planificación de procesos

------------------------------------------------------
           CONTENIDO DEL DIRECTORIO
------------------------------------------------------

build: Contiene archivos temporales generados por PyInstaller durante la creación del ejecutable.              
doc: Contiene mayormente documentos .pdf que almacenan captura de la ejecución de los lotes y links de importancia.              
procesos.csv: Define los lotes de procesos a simular.
Simulador_Pear.exe:El programa principal compilado para Windows. Ejecuta la simulación sin necesidad de tener Python instalado.
Simulador_Pear.py: El código fuente del simulador (el script original).                                                  
Simulador_Pear.spec: Archivo de configuración usado por PyInstaller para compilar el ejecutable.                         

------------------------------------------------------
                ADVERTENCIA IMPORTANTE
------------------------------------------------------

**NO MUEVA, CAMBIE EL NOMBRE O BORRE EL ARCHIVO `procesos.csv`.

El ejecutable `Simulador_Pear.exe` está configurado para buscar el archivo de entrada procesos.csv en el mismo directorio donde se ejecuta.
Si este archivo es movido o renombrado, el simulador no podrá cargar la información de los procesos y fallará con un error 
de "FileNotFoundError" (o similar).
Asegúrese de que `procesos.csv` y `Simulador_Pear.exe` permanezcan juntos en esta carpeta para su correcta ejecución.