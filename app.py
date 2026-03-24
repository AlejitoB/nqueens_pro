# app.py

from flask import Flask, request, jsonify, render_template
import random
import time
from typing import List

app = Flask(__name__)

# ───────────── CORS ─────────────
@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


# ───────────── INICIALIZACIÓN ─────────────
def crear_individuo(n: int) -> List[int]:
    ind = list(range(n))
    random.shuffle(ind)
    return ind


def inicializar_poblacion(tam: int, n: int):
    return [crear_individuo(n) for _ in range(tam)]


# ───────────── FITNESS ─────────────
def contar_conflictos(ind):
    n, c = len(ind), 0
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) == abs(ind[i] - ind[j]):
                c += 1
    return c


def aptitud(ind):
    n = len(ind)
    return n * (n - 1) // 2 - contar_conflictos(ind)


# ───────────── SELECCIÓN ─────────────
def seleccion_torneo(pop, apts, k):
    idx = random.sample(range(len(pop)), min(k, len(pop)))
    ganador = max(idx, key=lambda i: apts[i])
    return pop[ganador][:]


def seleccion_ruleta(pop, apts):
    total = sum(apts) + 1e-6
    punto = random.uniform(0, total)
    acum = 0
    for ind, apt in zip(pop, apts):
        acum += apt
        if acum >= punto:
            return ind[:]
    return pop[-1][:]


# ───────────── CRUCE (OX simple) ─────────────
def cruce(p1, p2):
    n = len(p1)
    a, b = sorted(random.sample(range(n), 2))

    h = [None] * n
    h[a:b] = p1[a:b]

    fill = [x for x in p2 if x not in h]
    j = 0
    for i in range(n):
        if h[i] is None:
            h[i] = fill[j]
            j += 1

    return h


# ───────────── MUTACIÓN ─────────────
def mutar(ind, tasa):
    r = ind[:]
    if random.random() < tasa:
        i, j = random.sample(range(len(ind)), 2)
        r[i], r[j] = r[j], r[i]
    return r


# ───────────── ALGORITMO GENÉTICO ─────────────
def algoritmo_genetico(
    n,
    tam_poblacion,
    max_generaciones,
    tasa_mutacion,
    metodo="torneo",
    k=3
):
    inicio = time.time()

    pop = inicializar_poblacion(tam_poblacion, n)
    historial = []

    mejor = None
    mejor_apt = -1
    gen_mejor = 0

    for gen in range(max_generaciones):
        apts = [aptitud(ind) for ind in pop]

        idx = max(range(len(pop)), key=lambda i: apts[i])
        mejor_gen = pop[idx]
        apt_gen = apts[idx]

        if apt_gen > mejor_apt:
            mejor = mejor_gen[:]
            mejor_apt = apt_gen
            gen_mejor = gen

        historial.append(contar_conflictos(mejor_gen))

        if contar_conflictos(mejor_gen) == 0:
            break

        nueva = []
        while len(nueva) < tam_poblacion:

            if metodo == "ruleta":
                p1 = seleccion_ruleta(pop, apts)
                p2 = seleccion_ruleta(pop, apts)
            else:
                p1 = seleccion_torneo(pop, apts, k)
                p2 = seleccion_torneo(pop, apts, k)

            hijo = cruce(p1, p2)
            hijo = mutar(hijo, tasa_mutacion)

            nueva.append(hijo)

        pop = nueva

    # detectar conflictos para pintar en frontend
    conflictos_celdas = []
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) == abs(mejor[i] - mejor[j]):
                conflictos_celdas.append([mejor[i], i])
                conflictos_celdas.append([mejor[j], j])

    return {
        "solucion": mejor,
        "conflictos": contar_conflictos(mejor),
        "historial": historial,
        "resuelto": contar_conflictos(mejor) == 0,
        "generacion": gen_mejor,
        "total_generaciones": len(historial),
        "aptitud": mejor_apt,
        "tiempo_ms": round((time.time() - inicio) * 1000, 2),
        "conflicto_celdas": conflictos_celdas
    }


# ───────────── RUTAS ─────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/resolver", methods=["POST"])
def resolver():
    data = request.get_json()

    resultado = algoritmo_genetico(
        n=int(data.get("n", 8)),
        tam_poblacion=int(data.get("tam_poblacion", 100)),
        max_generaciones=int(data.get("max_generaciones", 500)),
        tasa_mutacion=float(data.get("tasa_mutacion", 0.1)),
        metodo=data.get("metodo_seleccion", "torneo"),
        k=int(data.get("k_torneo", 3))
    )

    return jsonify(resultado)


if __name__ == "__main__":
    print("Servidor en http://127.0.0.1:5000")
    app.run(debug=True)