PARTICIONES_SO = {"id": "SO", "tam": 100, "dirInicio": 0}  #de 0 a 99
PARTICIONES_PROCESOS = [
    {"id": "A", "tam": 50, "dirInicio": 100, "ocupado": None},  # de 100 a 149
    {"id": "B", "tam": 150, "dirInicio": 150, "ocupado": None}, # de 150 a 299
    {"id": "C", "tam": 250, "dirInicio": 300, "ocupado": None}, # de 300 a 549
]
RUTA_PROCESOS = "procesos.csv"
PAUSAR = True  # pedir Enter en eventos

import re

def orden_id(pid: str):
    """
    Ordena IDs tipo A1, A2, A10 de forma natural.
    Devuelve (letras, número) para usar como key en sorted.
    """
    m = re.match(r"([A-Za-z]+)(\d+)$", pid)
    if m:
        return (m.group(1), int(m.group(2)))
    # Si no matchea el patrón, lo dejamos tal cual
    return (pid, 0)


def pausa(msg):
    if PAUSAR:
        try:
            input(msg + " [Enter] ")
        except EOFError:
            pass

# =========================
#  Best-Fit
# =========================
def best_fit_idx(tamReq):
    mejor_idx = -1
    menor_desperdicio = float('inf')

    for i, p in enumerate(PARTICIONES_PROCESOS): 
        if p["ocupado"] is None and p["tam"] >= tamReq:
            desperdicio = p["tam"] - tamReq
            if desperdicio < menor_desperdicio:
                menor_desperdicio = desperdicio
                mejor_idx = i
    return mejor_idx if mejor_idx != -1 else None

def tabla_particiones(procesos):
    filas = []
    
    # 1. Información del SO
    filas.append(f"{PARTICIONES_SO['id']:>2} | {PARTICIONES_SO['dirInicio']:>5} | {PARTICIONES_SO['tam']:>4} | {'SO':>8} | {'—':>10}")
     
    # 2. Información de las particiones de procesos
    for p_part in PARTICIONES_PROCESOS:
        id_proc = "—"
        fi = "—"

        if p_part["ocupado"] is not None:
            id_proc = p_part["ocupado"]
            proc_actual = next((x for x in procesos if x['ID'] == id_proc), None)

            if proc_actual is not None:
                fi = p_part["tam"] - proc_actual["MEM"] 

        filas.append(
            f"{p_part['id']:>2} | {p_part['dirInicio']:>5} | {p_part['tam']:>4} | {id_proc:>8} | {str(fi):>10}"
        )

    return "id | inicio | tam | ID Proceso | Fragmentación\n" + "\n".join(filas)

# =========================
#  lectura de procesos 
# =========================
def leer_procesos_csv(ruta):
    procs = []
    try:
        with open(ruta, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                pid, lle, raf, mem = line.split(",")
                procs.append({
                    "ID": pid.strip(),
                    "TA": int(lle),
                    "TI": int(raf),
                    "MEM": int(mem),
                    "TIrestante": int(raf),
                    "tInicio": None,
                    "tFin": None,
                    "partAsign": None,
                })
        
        # Validación máximo 10 procesos
        if len(procs) > 10:
            print(f"⚠️ ADVERTENCIA: Se cargaron {len(procs)} procesos, pero el máximo permitido es 10.")
            print("Se procesarán solo los primeros 10 procesos.")
            procs = procs[:10]
            
    except FileNotFoundError:
        print(f"ERROR: No se encontró el archivo '{ruta}'")
        return []
    except Exception as e:
        print(f"ERROR al leer el archivo: {e}")
        return []
        
    return procs

# =========================
#  SRTF
# =========================
def elegir_srtf(listo):
    """Devuelve el proceso de menor Tiempo restante"""
    if not listo:
        return None
    return sorted(
        listo,
        key=lambda p: (p["TIrestante"], p["TA"], p["ID"])
    )[0]

# =========================
#  simulación
# =========================
def simular():
    procesos = leer_procesos_csv(RUTA_PROCESOS)
    if not procesos:
        print("No hay procesos para simular.")
        return
        
    TIEMPO = 0
    # listas de colas/estados
    nuevo = []
    listo = []
    listoysuspendido = []
    ejecucion = None
    terminados = set()

    print("=== Particiones iniciales ===")
    print(tabla_particiones(procesos))
    pausa("Inicio.")

    # BUCLE PRINCIPAL DE LA SIMULACIÓN
    while len(terminados) < len(procesos):
        print(f"\n{'='*60}")
        print(f"INICIO DE CICLO t={TIEMPO}")
        print(f"{'='*60}")
        
        # ===================================================================
        # FASE 1: LLEGADAS (TA == TIEMPO) -> Estado NUEVO
        # ===================================================================
        llegados_en_ti = [p for p in procesos 
                          if p["TA"] == TIEMPO 
                          and p not in nuevo 
                          and p not in listo 
                          and p not in listoysuspendido 
                          and p != ejecucion
                          and p["ID"] not in terminados]
        
        if len(llegados_en_ti) > 1:
            print(f"t={TIEMPO:>3} | LLEGAN {len(llegados_en_ti)} PROCESOS SIMULTÁNEAMENTE:")
        
        for p in llegados_en_ti:
            print(f"t={TIEMPO:>3} | Llegó {p['ID']} (TA={p['TA']}, MEM={p['MEM']}, TI={p['TI']}) -> Estado NUEVO")
            nuevo.append(p)

        if len(llegados_en_ti) > 0:
            pausa("Llegadas procesadas.")

        # ===================================================================
        # FASE 2: ADMISIÓN (NUEVO -> LISTO o LISTO/SUSPENDIDO)
        # ===================================================================
        i = 0
        while i < len(nuevo):
            p = nuevo[i]
            
            # Verificar GDM (Grado de Multiprogramación)
            gdm_actual = len(listo) + (1 if ejecucion else 0)
            if gdm_actual >= 5:
                print(f"t={TIEMPO:>3} | Admisión de {p['ID']} bloqueada. GDM={gdm_actual}/5")
                break

            # Intentar asignación Best-Fit
            idx = best_fit_idx(p["MEM"])
            
            if idx is None:
                # No hay partición disponible -> LISTO/SUSPENDIDO
                listoysuspendido.append(p)
                nuevo.pop(i)
                print(f"t={TIEMPO:>3} | {p['ID']} -> LISTO/SUSPENDIDO (sin partición Best-Fit)")
            else:
                # Asignación exitosa -> LISTO
                PART = PARTICIONES_PROCESOS[idx]
                PART["ocupado"] = p["ID"]
                p["partAsign"] = PART["id"]
                p["TA"] = TIEMPO
                listo.append(p)
                nuevo.pop(i)
                print(f"t={TIEMPO:>3} | {p['ID']} asignado a Partición {PART['id']} -> LISTO")
                print(tabla_particiones(procesos))

        if len(llegados_en_ti) > 0:
            pausa("Admisión completada.")

        # ===================================================================
        # FASE 3: PLANIFICACIÓN SRTF (Despacho o Preempción)
        # CRÍTICO: Esto ocurre ANTES de ejecutar la unidad de tiempo
        # ===================================================================
        cand = elegir_srtf(listo)
        
        if cand is not None:
            if ejecucion is None:
                # DESPACHO: CPU libre, asignar candidato
                ejecucion = cand
                listo.remove(cand)
                if ejecucion["tInicio"] is None:
                    ejecucion["tInicio"] = TIEMPO
                print(f"t={TIEMPO:>3} | DESPACHO: CPU <- {ejecucion['ID']} (TI restante={ejecucion['TIrestante']})")
                pausa("Despacho realizado.")
                
            elif cand["TIrestante"] < ejecucion["TIrestante"]:
                # PREEMPCIÓN: Candidato tiene menos tiempo restante
                print(f"t={TIEMPO:>3} | PREEMPCIÓN: {ejecucion['ID']} (TI={ejecucion['TIrestante']}) desalojado")
                listo.append(ejecucion)
                ejecucion = cand
                listo.remove(cand)
                if ejecucion["tInicio"] is None:
                    ejecucion["tInicio"] = TIEMPO
                print(f"t={TIEMPO:>3} | CPU <- {ejecucion['ID']} (TI restante={ejecucion['TIrestante']})")
                pausa("Preempción realizada.")

        # ===================================================================
        # FASE 4: EJECUCIÓN (1 unidad de tiempo)
        # ===================================================================
        if ejecucion is None:
            print(f"t={TIEMPO:>3} | CPU OCIOSA")
        else:
            print(f"t={TIEMPO:>3} | EJECUTANDO: {ejecucion['ID']} | TI restante antes: {ejecucion['TIrestante']}")
            ejecucion["TIrestante"] -= 1
            print(f"t={TIEMPO:>3} | EJECUTANDO: {ejecucion['ID']} | TI restante después: {ejecucion['TIrestante']}")
            
            # ===================================================================
            # FASE 5: FINALIZACIÓN (si TI restante == 0)
            # ===================================================================
            if ejecucion["TIrestante"] == 0:
                # El proceso termina AL FINALIZAR este ciclo
                ejecucion["tFin"] = TIEMPO + 1
                pID_fin = ejecucion["ID"]
                print(f"t={TIEMPO:>3} | ✓ FINALIZA: {pID_fin} (tFin={TIEMPO + 1})")
                pausa("Proceso finalizado.")

                # Liberar partición
                for part in PARTICIONES_PROCESOS:
                    if part["ocupado"] == pID_fin:
                        part["ocupado"] = None
                        print(f"t={TIEMPO:>3} | Partición {part['id']} liberada")
                        break
                
                print(tabla_particiones(procesos))
                pausa("Partición liberada.")

                terminados.add(pID_fin)
                ejecucion = None

                # ===================================================================
                # FASE 6: SUBIDA DE PROCESOS (LISTO/SUSPENDIDO -> LISTO)
                # ===================================================================
                i = 0
                while i < len(listoysuspendido):
                    p = listoysuspendido[i]
                    
                    gdm_actual = len(listo) + (1 if ejecucion else 0)
                    if gdm_actual >= 5:
                        print(f"t={TIEMPO:>3} | No se pueden subir más procesos. GDM={gdm_actual}/5")
                        break
                        
                    idx = best_fit_idx(p["MEM"])
                    if idx is None:
                        i += 1  # Probar con el siguiente
                    else:
                        # Subir proceso a memoria
                        PART = PARTICIONES_PROCESOS[idx]
                        PART["ocupado"] = p["ID"]
                        p["partAsign"] = PART["id"]
                        p["TA"] = TIEMPO
                        listo.append(p)
                        listoysuspendido.pop(i)
                        print(f"t={TIEMPO:>3} | {p['ID']} SUBIDO: L/S -> LISTO (Partición {PART['id']})")
                        print(tabla_particiones(procesos))
                        pausa("Proceso subido a memoria.")

        # ===================================================================
        # RESUMEN DEL ESTADO ACTUAL
        # ===================================================================
        Nuevos = [x["ID"] for x in nuevo]
        Listos = [(x["ID"], x["TIrestante"]) for x in listo]
        Susp = [x["ID"] for x in listoysuspendido]
        Ejecutando = ejecucion["ID"] if ejecucion else "—"
        
        print(f"\n--- Estado al final de t={TIEMPO} ---")
        print(f"Nuevos: {Nuevos}")
        print(f"Listos: {Listos}")
        print(f"CPU: {Ejecutando}")
        print(f"Listos/Suspendidos: {Susp}")
        terminados_ordenados = sorted(terminados, key=orden_id)
        print(f"Terminados: {terminados_ordenados}")

        
        # Avanzar tiempo
        TIEMPO += 1

    # ===================================================================
    # RESULTADOS FINALES
    # ===================================================================
    print("\n" + "="*60)
    print("=== RESULTADOS FINALES ===")
    print("="*60)
    
    suma_retorno = 0
    suma_espera = 0
    total_procesos = len(procesos)
    
    print(f"\n{'ID':<4} | {'TA':>4} | {'TI':>4} | {'TIni':>5} | {'TFin':>5} | {'TR':>5} | {'TE':>5}")
    print("-" * 55)
    
    for p in sorted(procesos, key=lambda x: orden_id(x["ID"])):

        tiempoRetorno = p["tFin"] - p["TA"]
        tiempoEspera = tiempoRetorno - p["TI"]
        
        suma_retorno += tiempoRetorno
        suma_espera += tiempoEspera
        
        print(f"{p['ID']:<4} | {p['TA']:>4} | {p['TI']:>4} | {p['tInicio']:>5} | {p['tFin']:>5} | {tiempoRetorno:>5} | {tiempoEspera:>5}")
    
    print("\n" + "="*60)
    print("=== ESTADÍSTICAS ===")
    print("="*60)
    promedio_retorno = suma_retorno / total_procesos
    promedio_espera = suma_espera / total_procesos
    rendimiento = total_procesos / TIEMPO
    
    print(f"Tiempo Total de Simulación: {TIEMPO} unidades")
    print(f"Tiempo de Retorno Promedio: {promedio_retorno:.2f}")
    print(f"Tiempo de Espera Promedio: {promedio_espera:.2f}")
    print(f"Rendimiento del Sistema: {rendimiento:.4f} trabajos/unidad de tiempo")

if __name__ == "__main__":
    simular()
