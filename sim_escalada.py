import math
import random
import numpy as np
import matplotlib.pyplot as plt

# --- PARÁMETROS BASE ---
MIN_STEP_Y = 75
MAX_STEP_Y = 125

# Escenario A: ANTES (actual en index_2.html)
RAZAS_ANTES = {
    "hombre": {"max_reach": 215, "dur_bonus": 0.0,   "wind_resist": 1.0,  "color": "#e67e22"},
    "mujer":  {"max_reach": 205, "dur_bonus": 0.35,  "wind_resist": 1.0,  "color": "#16a085"},
    "elfo":   {"max_reach": 245, "dur_bonus": -0.15, "wind_resist": 1.0,  "color": "#27ae60"},
    "alien":  {"max_reach": 225, "dur_bonus": 0.20,  "wind_resist": 1.0,  "color": "#3498db"},
}

# Escenario B: DESPUÉS (balanceado con wind_resist distinto por raza)
RAZAS_DESPUES = {
    "hombre": {"max_reach": 215, "dur_bonus": 0.0,   "wind_resist": 0.90, "color": "#e67e22"},
    "mujer":  {"max_reach": 205, "dur_bonus": 0.35,  "wind_resist": 0.85, "color": "#16a085"},
    "elfo":   {"max_reach": 245, "dur_bonus": -0.15, "wind_resist": 1.10, "color": "#27ae60"},
    "alien":  {"max_reach": 225, "dur_bonus": 0.20,  "wind_resist": 0.75, "color": "#3498db"},
}

def tiempo_salto(dist):
    return max(0.26, min(0.45, dist / 460.0))

def duracion_roca_fragil(score_m, bonus=0.0, piso=1.3):
    return max(piso, 2.8 - (score_m * 0.03)) + bonus

def simulate_character(name, cfg, grab_margin, rock_floor, runs=3000, seed=42):
    rng = random.Random(seed + hash(name) % 1000)
    heights = []
    causes = {"viento": 0, "cuervo": 0, "roca": 0}

    for _ in range(runs):
        score = 0.0
        alive = True
        t_clock = rng.uniform(0, 100)
        max_reach = cfg["max_reach"]
        dur_bonus = cfg["dur_bonus"]
        wind_mult = cfg["wind_resist"]

        while alive and score < 250:
            dy = rng.uniform(MIN_STEP_Y, MAX_STEP_Y)
            max_dx = math.sqrt(max(0, max_reach**2 - dy**2))
            dx = rng.uniform(-min(140, max_dx), min(140, max_dx))
            T = tiempo_salto(math.hypot(dx, dy))

            # Decisión en la roca
            is_fragile = rng.random() >= 0.25
            reaction_time = rng.uniform(0.35, 1.45)
            if is_fragile:
                rock_life = duracion_roca_fragil(score, dur_bonus, piso=rock_floor)
                if reaction_time > rock_life:
                    causes["roca"] += 1
                    alive = False
                    break

            t_clock += reaction_time

            # Viento dinámico multiplicado por la sensibilidad de cada raza
            max_base = min(200, 45 + score * 3)
            max_gust = 120 + min(180, score * 2.5)
            base_wind = (math.sin(t_clock * 0.7) * 0.65 + math.sin(t_clock * 1.9) * 0.35) * max_base
            gust = rng.choice([-1, 1]) * max_gust if rng.random() < 0.35 else 0
            wind = (base_wind + gust) * wind_mult

            if abs(wind * T) > grab_margin:
                causes["viento"] += 1
                alive = False
                break

            # Cuervo en picada (45% de chance al detectar al jugador)
            crow_spawn_rate = min(0.28, 0.08 + score * 0.002)
            if rng.random() < crow_spawn_rate * 0.45 and rng.random() < 0.35:
                causes["cuervo"] += 1
                alive = False
                break

            t_clock += T
            score += dy / 10.0

        heights.append(score)

    arr = np.array(heights)
    return {
        "nombre": name.capitalize(),
        "media": round(float(arr.mean()), 1),
        "p90": round(float(np.percentile(arr, 90)), 1),
        "max": round(float(arr.max()), 1),
        "viento_pct": round((causes["viento"] / runs) * 100, 1),
        "cuervo_pct": round((causes["cuervo"] / runs) * 100, 1),
        "roca_pct": round((causes["roca"] / runs) * 100, 1),
    }

def imprimir_tabla(titulo, resultados):
    print(f"\n=== {titulo} ===")
    print(f"{'Raza':<8} | {'Media':>7} | {'P90':>7} | {'Max':>7} | {'Viento':>7} | {'Cuervo':>7} | {'Roca':>6}")
    print("-" * 68)
    for r in resultados:
        print(f"{r['nombre']:<8} | {r['media']:>6.1f}m | {r['p90']:>6.1f}m | {r['max']:>6.1f}m | "
              f"{r['viento_pct']:>6.1f}% | {r['cuervo_pct']:>6.1f}% | {r['roca_pct']:>5.1f}%")

# --- CORRER SIMULACIONES ---
res_antes = [simulate_character(k, v, grab_margin=38, rock_floor=1.30) for k, v in RAZAS_ANTES.items()]
res_despues = [simulate_character(k, v, grab_margin=50, rock_floor=0.95) for k, v in RAZAS_DESPUES.items()]

imprimir_tabla("ANTES (GRAB_MARGIN=38px, sin windResist)", res_antes)
imprimir_tabla("DESPUÉS (GRAB_MARGIN=50px, roca piso=0.95s, windResist por raza)", res_despues)

# --- GRÁFICO COMPARATIVO ---
nombres = [r["nombre"] for r in res_antes]
medias_antes = [r["media"] for r in res_antes]
medias_despues = [r["media"] for r in res_despues]

x = np.arange(len(nombres))
width = 0.36

fig, ax = plt.subplots(figsize=(9, 5))
b1 = ax.bar(x - width/2, medias_antes, width, label="Antes (margen 38px, sin windResist)", color="#95a5a6")
b2 = ax.bar(x + width/2, medias_despues, width, label="Después (margen 50px + windResist)", color="#3498db")

ax.bar_label(b1, padding=3, fmt="%.1f m")
ax.bar_label(b2, padding=3, fmt="%.1f m")

ax.set_title("Comparación de altura media alcanzada por raza (3.000 partidas c/u)")
ax.set_ylabel("Altura media (m)")
ax.set_xticks(x)
ax.set_xticklabels(nombres)
ax.axhline(50, color="#e67e22", linestyle="--", alpha=0.7, label="Cambio de bioma MDT (50 m)")
ax.legend()
ax.grid(axis="y", alpha=0.25)

plt.tight_layout()
plt.show()