#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# =========================
#  CONFIG: particiones fijas
# =========================
PARTICIONES = [
    {"id": "A", "tam": 64,  "pid": None},
    {"id": "B", "tam": 96,  "pid": None},
    {"id": "C", "tam": 128, "pid": None},
    {"id": "D", "tam": 32,  "pid": None},
]

RUTA_PROCESOS = "procesos.csv"
PAUSAR = True  # pedir Enter en eventos

def pausa(msg):
    if PAUSAR:
        try:
            input(msg + " [Enter] ")
        except EOFError:
            pass

# =========================
#  utilidades Best-Fit
# =========================
def best_fit_idx(req):
    """Devuelve índice de la partición LIBRE con menor desperdicio que alcance."""
    mejor = None
    for i, p in enumerate(PARTICIONES):
        if p["pid"] is None and p["tam"] >= req:
            desperdicio = p["tam"] - req
            if mejor is None or desperdicio < mejor[0]:
                mejor = (desperdicio, i)
    return None if mejor is None else mejor[1]

def tabla_particiones():
    filas = []
    for p in PARTICIONES:
        estado = "LIBRE" if p["pid"] is None else f"PID={p['pid']}"
        filas.append(f"{p['id']:>2} | {p['tam']:>4} | {estado}")
    return "id | tam | estado\n" + "\n".join(filas)

# =========================
#  lectura de procesos (una vez)
# =========================
def leer_procesos_csv(path):
    procs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            pid, lle, raf, mem = line.split(",")
            procs.append({
                "pid": pid.strip(),
                "llegada": int(lle),
                "rafaga": int(raf),
                "mem": int(mem),
                "restante": int(raf),
                "ini": None,
                "fin": None,
                "part": None,  # id partición si está en principal
            })
    return procs

# =========================
#  SRTF helper
# =========================
def elegir_srtf(ready):
    """ready: lista de procesos. Devuelve el de menor restante (tie: llegada, luego pid)."""
    if not ready:
        return None
    return sorted(
        ready,
        key=lambda p: (p["restante"], p["llegada"], p["pid"])
    )[0]

# =========================
#  simulación
# =========================
def simular():
    procesos = leer_procesos_csv(RUTA_PROCESOS)  # ← se lee UNA sola vez
    TI = 0

    # colas/estados
    ready = []           # listos (ya en partición)
    mem_sec = []         # memoria secundaria (FIFO)
    running = None       # proceso en CPU
    terminados = set()   # pids terminados

    print("=== Particiones iniciales ===")
    print(tabla_particiones())
    pausa("Inicio.")

    # corre hasta terminar todos
    total = len(procesos)
    while len(terminados) < total:

        # 1) Llegadas en TI
        for p in procesos:
            if p["llegada"] == TI:
                print(f"t={TI:>3} | Llega {p['pid']} (raf={p['rafaga']}, mem={p['mem']})")
                pausa("Llegada.")
                idx = best_fit_idx(p["mem"])
                if idx is None:
                    mem_sec.append(p)
                    print(f"t={TI:>3} | {p['pid']} -> Memoria Secundaria (no hay partición suficiente)")
                    pausa("A secundaria.")
                else:
                    PART = PARTICIONES[idx]
                    PART["pid"] = p["pid"]
                    p["part"] = PART["id"]
                    ready.append(p)
                    print(f"t={TI:>3} | Asignado {p['pid']} en Partición {PART['id']} (Best-Fit)")
                    print(tabla_particiones())
                    pausa("Asignación.")

        # 2) SRTF (posible despacho/preempción)
        cand = elegir_srtf(ready)
        if cand is not None:
            if running is None:
                running = cand
                ready.remove(cand)
                if running["ini"] is None:
                    running["ini"] = TI
                print(f"t={TI:>3} | CPU -> {running['pid']} (rem={running['restante']})")
                pausa("Despacho.")
            else:
                if cand is not running and cand["restante"] < running["restante"]:
                    # preempción
                    ready.append(running)
                    running = cand
                    ready.remove(cand)
                    if running["ini"] is None:
                        running["ini"] = TI
                    print(f"t={TI:>3} | Preempción -> CPU {running['pid']} (rem={running['restante']})")
                    pausa("Preempción.")

        # 3) Ejecutar 1 unidad de CPU
        if running is None:
            print(f"t={TI:>3} | CPU ociosa")
        else:
            running["restante"] -= 1
            print(f"t={TI:>3} | Ejecuta {running['pid']}; rem={running['restante']}")
            if running["restante"] == 0:
                running["fin"] = TI + 1
                pid_fin = running["pid"]
                print(f"t={TI:>3} | Finaliza {pid_fin}")
                pausa("Finalización.")

                # liberar partición
                for part in PARTICIONES:
                    if part["pid"] == pid_fin:
                        part["pid"] = None
                        break
                print(tabla_particiones())
                pausa("Liberación.")

                terminados.add(pid_fin)
                running = None

                # 4) Tras liberar: intentar subir desde secundaria (FIFO) UNA pasada
                i = 0
                while i < len(mem_sec):
                    p = mem_sec[i]
                    idx = best_fit_idx(p["mem"])
                    if idx is None:
                        i += 1
                    else:
                        PART = PARTICIONES[idx]
                        PART["pid"] = p["pid"]
                        p["part"] = PART["id"]
                        ready.append(p)
                        mem_sec.pop(i)
                        print(f"t={TI:>3} | {p['pid']} sube Secundaria -> Partición {PART['id']} (Best-Fit)")
                        print(tabla_particiones())
                        pausa("Subida.")

                # re-evaluar posible despacho después de subida
                cand = elegir_srtf(ready)
                if cand is not None and running is None:
                    running = cand
                    ready.remove(cand)
                    if running["ini"] is None:
                        running["ini"] = TI
                    print(f"t={TI:>3} | CPU -> {running['pid']} (rem={running['restante']})")
                    pausa("Despacho.")

        # 5) Mostrar resumen
        rdy = [(p["pid"], p["restante"]) for p in ready]
        sec = [p["pid"] for p in mem_sec]
        corriendo = running["pid"] if running else "—"
        print(f"      Ready: {rdy} | CPU: {corriendo} | Secundaria: {sec}")

        # avanzar tiempo
        TI += 1

    # 6) Resultados
    print("\n=== Resultados ===")
    for p in sorted(procesos, key=lambda x: x["pid"]):
        tat = p["fin"] - p["llegada"]
        wt  = tat - p["rafaga"]
        print(f"{p['pid']}: llegada={p['llegada']}, rafaga={p['rafaga']}, fin={p['fin']}, TAT={tat}, WT={wt}")

if __name__ == "__main__":
    simular()
