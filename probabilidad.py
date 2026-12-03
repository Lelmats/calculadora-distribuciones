# Max Rivera - Diciembre 12 de 2026 - Calculadora de distribuciones
# Calculadora de distribuciones - Probabilidad y Estadistica (MOCA)
# version web: este python corre dentro del navegador con pyscript
# cada tema tiene su pagina en la carpeta html/
# python hace las cuentas y llena los {{huecos}} del html

import io
import re
import math
import base64
from html import escape

import numpy as np
from scipy import stats, integrate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pyscript import document, window
from pyodide.ffi import create_proxy

AZUL = "#2b5ea7"
GRIS = "#c9cdd4"


# ---------- leer lo que escribio el usuario ----------

def dato(d, nombre, defecto):
    # si el dato no viene en el formulario se usa el de defecto
    if nombre not in d:
        d[nombre] = defecto
    return d[nombre]


def numero(d, nombre, defecto):
    texto = dato(d, nombre, defecto)
    try:
        return float(texto)
    except ValueError:
        raise ValueError(f"'{texto}' no es un número")


def lista(d, nombre, defecto):
    # "1, 2, 3" -> [1.0, 2.0, 3.0]
    texto = dato(d, nombre, defecto)
    try:
        return [float(x) for x in texto.split(",")]
    except ValueError:
        raise ValueError("revisa la lista, van números separados por coma")


def condicion(texto):
    # convierte "1 <= x <= 3" en una funcion que dice si un x cumple
    t = texto.replace(" ", "")
    if "<" not in t and ">" not in t:
        t = t.replace("=", "==")   # x = 2 en python es x == 2
    return lambda x: eval(t, {"__builtins__": {}}, {"x": x})


def limites(texto):
    # "14 < x < 18" -> (14, 18), "x < 2" -> (-inf, 2), "x > 2" -> (2, inf)
    # en las continuas da igual < que <=, por eso se borra el =
    t = texto.replace(" ", "").replace("=", "")
    if "<x<" in t:
        a, b = t.split("<x<")
        return float(a), float(b)
    if t.startswith("x<"):
        return -math.inf, float(t[2:])
    if t.startswith("x>"):
        return float(t[2:]), math.inf
    return float(t[1:]), float(t[1:])   # x = 2, un solo punto


def funcion_de_x(texto):
    # convierte un texto como "pi*x^2" en una funcion de python
    # max(a, b) sirve para cobros por tramos, por ejemplo 99 + 10*max(x - 20, 0)
    permitidas = {"__builtins__": {}, "exp": np.exp, "sqrt": np.sqrt, "pi": np.pi,
                  "max": np.maximum, "min": np.minimum}
    return lambda x: eval(texto.replace("^", "**"), permitidas, {"x": x})


# ---------- graficas ----------

def a_imagen(fig):
    # la grafica se guarda como png y se mete en el html
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return '<img class="grafica" src="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '">'


def grafica_vacia():
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_title("Sin gráfica: corrige los datos")
    return a_imagen(fig)


def barras(xs, ys, colores, titulo, curva=None):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(xs, ys, color=colores)
    if curva:   # la normal encima, para el tema 11
        xx = np.linspace(min(xs), max(xs), 300)
        ax.plot(xx, curva(xx), color="black")
    ax.set_title(titulo)
    return a_imagen(fig)


def escalera(xs, F):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.step(xs, F, where="post", color=AZUL)
    ax.set_title("Acumulada F(x) = P(X ≤ x)")
    return a_imagen(fig)


def curva(xx, yy, a, b, titulo):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(xx, yy, color="black")
    ax.fill_between(xx, yy, where=(xx >= a) & (xx <= b), color=AZUL, alpha=0.3)
    ax.set_title(titulo)
    return a_imagen(fig)


def tabla(filas):
    html = ""
    for nombre, valor in filas:
        html += f"<tr><td>{nombre}</td><td>{valor}</td></tr>"
    return "<table>" + html + "</table>"


# ---------- pagina de una distribucion ----------
# todas las distribuciones terminan llamando a esta funcion

def distribucion(X, d, codigo, pregunta, xs=None, q="0.5"):
    pregunta = dato(d, "consulta", pregunta)
    vista = dato(d, "vista", "prob")
    q = numero(d, "q", q)
    huecos = {"codigo": f'<p class="codigo">X = {escape(codigo)}</p>'}

    if hasattr(X, "pmf"):   # discreta
        cumple = condicion(pregunta)
        if xs is None:   # de donde casi empieza a donde casi termina
            xs = list(range(int(X.ppf(0.000001)), int(X.ppf(0.999999)) + 1))
        p = sum(X.pmf(x) for x in xs if cumple(x))
        if vista == "prob":
            colores = [AZUL if cumple(x) else GRIS for x in xs]
            huecos["grafica"] = barras(xs, X.pmf(xs), colores, "p(x): en azul lo que pide la pregunta")
        else:
            huecos["grafica"] = escalera(xs, X.cdf(xs))
    else:   # continua
        a, b = limites(pregunta)
        p = X.cdf(b) - X.cdf(a)
        izq, der = X.ppf(0.001), X.ppf(0.999)
        margen = (der - izq) * 0.1
        xx = np.linspace(izq - margen, der + margen, 400)
        if vista == "prob":
            huecos["grafica"] = curva(xx, X.pdf(xx), a, b, "f(x): el área azul es la probabilidad")
        else:
            huecos["grafica"] = curva(xx, X.cdf(xx), 0, 0, "Acumulada F(x) = P(X ≤ x)")
        huecos["percentil"] = f'<p class="respuesta">P(X ≤ x) = {q}  →  x = {X.ppf(q):.4f}</p>'

    huecos["respuesta"] = f'<p class="respuesta">P({escape(pregunta)}) = {p:.5f}</p>'

    # valor esperado de una funcion: E[h(X)], por ejemplo el area esperada pi*x^2
    texto_h = dato(d, "h", "x^2")
    try:
        esperado = X.expect(funcion_de_x(texto_h))
        huecos["esperado"] = f'<p class="respuesta">E[{escape(texto_h)}] = {esperado:.4f}</p>'
    except Exception as e:
        huecos["esperado"] = f'<p class="error">no pude calcular E[h(X)]: {escape(str(e))}</p>'
    huecos["resumen"] = tabla([
        ("Media", round(X.mean(), 4)),
        ("Varianza", round(X.var(), 4)),
        ("Desviación", round(X.std(), 4)),
        ("Mediana", round(X.median(), 4)),
    ])
    return huecos


def prob_tabla_z(mu, sigma, a, b):
    # como en clase: se pasa a z con 2 decimales y se busca en la tabla
    za = round((a - mu) / sigma, 2)
    zb = round((b - mu) / sigma, 2)
    return stats.norm.cdf(zb) - stats.norm.cdf(za), za, zb


# ---------- temas 1 al 13: distribuciones ----------

def va_discreta(d):
    xs = lista(d, "valores", "0, 1, 2, 3")
    ps = lista(d, "probs", "0.1, 0.3, 0.4, 0.2")
    if len(xs) != len(ps):
        raise ValueError("tiene que haber una p(x) por cada x")
    if abs(sum(ps) - 1) > 0.001:
        raise ValueError("las p(x) tienen que sumar 1")
    X = stats.rv_discrete(values=(xs, ps))
    return distribucion(X, d, "stats.rv_discrete(values=(x, p))", "x <= 1", xs=xs)


def uniforme_discreta(d):
    xs = lista(d, "valores", "1, 2, 3, 4, 5, 6")
    n = len(xs)
    X = stats.rv_discrete(values=(xs, [1 / n] * n))
    return distribucion(X, d, "stats.rv_discrete(values=(x, [1/n]*n))", "x >= 5", xs=xs)


def binomial(d):
    n = int(numero(d, "n", "6"))
    p = numero(d, "p", "0.5")
    X = stats.binom(n, p)
    return distribucion(X, d, f"stats.binom(n={n}, p={p})", "2 <= x <= 4")


def hipergeometrica(d):
    N = int(numero(d, "N", "20"))
    M = int(numero(d, "M", "12"))
    n = int(numero(d, "n", "6"))
    # ojo: en scipy los nombres van al reves que en clase
    X = stats.hypergeom(N, M, n)
    return distribucion(X, d, f"stats.hypergeom({N}, {M}, {n})  # población, éxitos, muestra", "x >= 4")


def binomial_negativa(d):
    modo = dato(d, "modo", "fallas")
    r = int(numero(d, "r", "5"))
    p = numero(d, "p", "0.2")
    if modo == "fallas":
        X = stats.nbinom(r, p)
        codigo = f"stats.nbinom(n={r}, p={p})"
    else:
        X = stats.nbinom(r, p, loc=r)   # loc=r para contar intentos
        codigo = f"stats.nbinom(n={r}, p={p}, loc={r})"
    return distribucion(X, d, codigo, "x <= 10")


def geometrica(d):
    modo = dato(d, "modo", "fallas")
    p = numero(d, "p", "0.5")
    if modo == "intentos":
        X = stats.geom(p)
        codigo = f"stats.geom(p={p})"
    else:
        X = stats.geom(p, loc=-1)   # loc=-1 para que empiece en 0
        codigo = f"stats.geom(p={p}, loc=-1)"
    return distribucion(X, d, codigo, "x <= 2")


def poisson(d):
    modo = dato(d, "modo", "directo")
    mu = numero(d, "mu", "4")
    alfa = numero(d, "alfa", "8")
    t = numero(d, "t", "1")
    n = numero(d, "n", "10000")
    p = numero(d, "p", "0.001")
    if modo == "proceso":
        mu = alfa * t
    if modo == "aprox":
        mu = n * p
    if mu <= 0:
        raise ValueError("μ debe ser mayor que 0")
    return distribucion(stats.poisson(mu), d, f"stats.poisson(mu={mu})", "x <= 4")


def va_continua(d):
    modo = dato(d, "modo", "formula")
    texto = dato(d, "f", "90*x^8*(1-x)")
    A = numero(d, "A", "0")
    B = numero(d, "B", "1")
    xs_tabla = lista(d, "xs", "0, 0.5, 1")
    fs_tabla = lista(d, "fs", "0, 2, 0")

    if modo == "tabla":
        if len(xs_tabla) != len(fs_tabla):
            raise ValueError("tiene que haber una f(x) por cada x")
        A = min(xs_tabla)
        B = max(xs_tabla)
        texto = f"tabla de {len(xs_tabla)} puntos"

        # entre los puntos de la tabla se une con lineas rectas
        def f(x):
            return np.interp(x, xs_tabla, fs_tabla)
    else:
        f = funcion_de_x(texto)

    area = integrate.quad(f, A, B)[0]
    if abs(area - 1) > 0.01:
        raise ValueError(f"el área bajo f(x) da {area:.4f} y no 1, no es una densidad")

    # la F(x) se saca sumando trapecios chiquitos, asi es mas rapido que integrar cada vez
    xs = np.linspace(A, B, 10001)
    F = integrate.cumulative_trapezoid(f(xs), xs, initial=0)

    # con la f(x) y la F(x), scipy saca lo demas (ppf, media, varianza...)
    class Densidad(stats.rv_continuous):
        def _pdf(self, x):
            return f(x)

        def _cdf(self, x):
            return np.interp(x, xs, F)

    X = Densidad(a=A, b=B)()
    return distribucion(X, d, f"Densidad(a={A}, b={B})  # f(x) = {texto}", "x <= 0.5")


def uniforme_continua(d):
    A = numero(d, "A", "7.5")
    B = numero(d, "B", "20")
    X = stats.uniform(A, B - A)
    return distribucion(X, d, f"stats.uniform(loc={A}, scale={B - A})", "10 < x < 15")


def normal(d):
    mu = numero(d, "mu", "15")
    sigma = numero(d, "sigma", "1.25")
    X = stats.norm(mu, sigma)
    huecos = distribucion(X, d, f"stats.norm(loc={mu}, scale={sigma})", "14 < x < 18", q="0.95")
    # la respuesta se cambia por la de la tabla z
    a, b = limites(d["consulta"])
    p, za, zb = prob_tabla_z(mu, sigma, a, b)
    huecos["respuesta"] = f'<p class="respuesta">P({escape(d["consulta"])}) = {p:.5f}   (z = {za} y {zb})</p>'
    return huecos


def aproximacion_normal(d):
    n = int(numero(d, "n", "100"))
    p = numero(d, "p", "0.4")
    mu = n * p
    sigma = math.sqrt(n * p * (1 - p))
    X = stats.binom(n, p)
    huecos = distribucion(X, d, f"stats.binom(n={n}, p={p}) y stats.norm({mu}, {sigma:.4f})", "30 <= x <= 45")

    # los x que entran y la correccion por continuidad (medio punto de cada lado)
    cumple = condicion(d["consulta"])
    entran = [x for x in range(n + 1) if cumple(x)]
    aprox, za, zb = prob_tabla_z(mu, sigma, entran[0] - 0.5, entran[-1] + 0.5)
    exacta = sum(X.pmf(x) for x in entran)
    huecos["respuesta"] = (f'<p class="respuesta">P({escape(d["consulta"])}) ≈ {aprox:.4f}'
                           f'   (exacta: {exacta:.4f})</p>')

    if d["vista"] == "prob":   # se dibuja otra vez con la normal encima
        xs = list(range(int(X.ppf(0.0001)), int(X.ppf(0.9999)) + 1))
        colores = [AZUL if cumple(x) else GRIS for x in xs]
        huecos["grafica"] = barras(xs, X.pmf(xs), colores, "Binomial (barras) y normal (línea)",
                                   curva=stats.norm(mu, sigma).pdf)
    return huecos


def exponencial(d):
    modo = dato(d, "modo", "lam")
    valor = numero(d, "valor", "0.15")
    c = numero(d, "c", "0.5")
    if modo == "lam":
        lam = valor
    else:
        lam = 1 / valor   # beta es la media
    X = stats.expon(c, 1 / lam)
    return distribucion(X, d, f"stats.expon(loc={c}, scale={1 / lam:.4f})", "x <= 6")


def poisson_exponencial(d):
    alfa = numero(d, "alfa", "2")
    t = numero(d, "t", "1")
    # T = tiempo hasta el primer evento, es exponencial con media 1/alfa
    X = stats.expon(scale=1 / alfa)
    huecos = distribucion(X, d, f"stats.expon(scale={1 / alfa})", "x > 1")
    huecos["resumen"] += f"<p>P(T > t) = P(N(t) = 0) = e^(−α·t) = {math.exp(-alfa * t):.5f}</p>"
    return huecos


# ---------- temas 14 al 16: datos ----------

def asimetria_curtosis(d):
    datos = np.array(lista(d, "datos", "2, 3, 3, 4, 4, 4, 5, 5, 6, 9"))
    media = datos.mean()
    mediana = np.median(datos)
    g1 = stats.skew(datos)
    b2 = stats.kurtosis(datos, fisher=False)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(datos, color=GRIS, edgecolor="white")
    ax.axvline(media, color=AZUL, label="media")
    ax.axvline(mediana, color="black", linestyle="--", label="mediana")
    ax.legend()
    ax.set_title("Histograma de los datos")

    return {
        "resultados": tabla([
            ("n", len(datos)),
            ("Media", round(media, 4)),
            ("Mediana", mediana),
            ("Varianza (m2)", round(np.var(datos), 4)),
            ("Asimetría g1", round(g1, 4)),
            ("Curtosis β2 (normal = 3)", round(b2, 4)),
            ("Exceso g2 = β2 − 3", round(b2 - 3, 4)),
        ]),
        "grafica": a_imagen(fig),
    }


def tendencia_central(d):
    modo = dato(d, "modo", "sueltos")
    datos = lista(d, "datos", "4, 8, 6, 5, 3, 8, 9, 8, 5")
    clases = dato(d, "clases", "10-20, 20-30, 30-40, 40-50, 50-60")
    f = lista(d, "frecuencias", "3, 8, 12, 5, 2")

    if modo == "sueltos":
        valores, cuantas = np.unique(datos, return_counts=True)
        moda = valores[cuantas == cuantas.max()]
        colores = [AZUL if c == cuantas.max() else GRIS for c in cuantas]
        return {
            "resultados": tabla([
                ("n", len(datos)),
                ("Media", round(np.mean(datos), 4)),
                ("Mediana", np.median(datos)),
                ("Moda", ", ".join(str(m) for m in moda)),
            ]),
            "grafica": barras([str(v) for v in valores], cuantas, colores, "Frecuencias (en azul la moda)"),
        }

    # agrupados
    desde = [float(c.split("-")[0]) for c in clases.split(",")]
    hasta = [float(c.split("-")[1]) for c in clases.split(",")]
    n = sum(f)
    marcas = [(a + b) / 2 for a, b in zip(desde, hasta)]
    media = sum(fi * m for fi, m in zip(f, marcas)) / n

    # mediana: la primera clase donde la acumulada llega a n/2
    acumulada = 0
    for i in range(len(f)):
        if acumulada + f[i] >= n / 2:
            break
        acumulada += f[i]
    mediana = desde[i] + (n / 2 - acumulada) / f[i] * (hasta[i] - desde[i])

    # moda: la clase con mas frecuencia
    k = f.index(max(f))
    d1 = f[k] - (f[k - 1] if k > 0 else 0)
    d2 = f[k] - (f[k + 1] if k < len(f) - 1 else 0)
    moda = desde[k] + d1 / (d1 + d2) * (hasta[k] - desde[k])

    colores = [AZUL if j == k else GRIS for j in range(len(f))]
    return {
        "resultados": tabla([("n", n), ("Media", round(media, 4)), ("Mediana", round(mediana, 4)),
                             ("Moda", round(moda, 4))]),
        "grafica": barras(clases.split(","), f, colores, "Clases (en azul la clase modal)"),
    }


def cuantiles(d):
    datos = sorted(lista(d, "datos", "1, 14, 11, 9, 9, 8, 4, 20, 5, 8.9, 21, 9.2, 3, 2, 0.3"))
    partes = int(dato(d, "tipo", "10"))
    k = int(numero(d, "k", "7"))
    if k < 1 or k >= partes:
        raise ValueError(f"k tiene que ir de 1 a {partes - 1}")
    n = len(datos)
    posicion = k * (n + 1) / partes
    # method="weibull" es la formula k(n+1)/partes de clase
    valor = np.quantile(datos, k / partes, method="weibull")
    Q = np.quantile(datos, [0.25, 0.5, 0.75], method="weibull")

    colores = [AZUL if j + 1 <= posicion else GRIS for j in range(n)]
    return {
        "resultados": tabla([
            ("n", n),
            ("Posición k(n+1)/partes", round(posicion, 4)),
            ("Resultado", round(valor, 4)),
            ("Q1, Q2, Q3", f"{Q[0]:.4g}, {Q[1]:.4g}, {Q[2]:.4g}"),
            ("Rango intercuartil", round(Q[2] - Q[0], 4)),
        ]),
        "grafica": barras(range(1, n + 1), datos, colores, "Datos ordenados (en azul los de abajo)"),
    }


def librerias(d):
    # el tema 17 es solo la tabla del html, no hace cuentas
    return {}


# ---------- paginas ----------

# numero de tema: (archivo html, funcion que hace las cuentas)
TEMAS = {
    "1": ("01_va_discreta.html", va_discreta),
    "2": ("02_uniforme_discreta.html", uniforme_discreta),
    "3": ("03_binomial.html", binomial),
    "4": ("04_hipergeometrica.html", hipergeometrica),
    "5": ("05_binomial_negativa.html", binomial_negativa),
    "6": ("06_geometrica.html", geometrica),
    "7": ("07_poisson.html", poisson),
    "8": ("08_va_continua.html", va_continua),
    "9": ("09_uniforme_continua.html", uniforme_continua),
    "10": ("10_normal.html", normal),
    "11": ("11_aproximacion_normal.html", aproximacion_normal),
    "12": ("12_exponencial.html", exponencial),
    "13": ("13_poisson_exponencial.html", poisson_exponencial),
    "14": ("14_asimetria_curtosis.html", asimetria_curtosis),
    "15": ("15_tendencia_central.html", tendencia_central),
    "16": ("16_cuantiles.html", cuantiles),
    "17": ("17_librerias.html", librerias),
}


def leer(archivo):
    with open("html/" + archivo, encoding="utf-8") as f:
        return f.read()


def pagina_tema(numero, d):
    archivo, funcion = TEMAS[numero]
    html = leer(archivo)
    try:
        huecos = funcion(d)
    except Exception as e:
        error = f'<p class="error">{escape(str(e))}</p>'
        huecos = {"codigo": error, "resultados": error, "grafica": grafica_vacia()}

    # en los select se marca la opcion elegida
    for nombre in ["modo", "tipo", "vista"]:
        if nombre in d:
            html = html.replace(f'<option value="{d[nombre]}">', f'<option value="{d[nombre]}" selected>')
    # lo que escribio el usuario se queda en los campos
    for nombre, valor in d.items():
        html = html.replace("{{" + nombre + "}}", escape(valor))
    # los huecos con los resultados
    for nombre, valor in huecos.items():
        html = html.replace("{{" + nombre + "}}", valor)
    html = re.sub(r"\{\{\w+\}\}", "", html)   # los huecos que no se usaron se borran
    return html


# ---------- la pagina en el navegador ----------
# el tema va en la direccion despues del #, por ejemplo  .../#3  es la binomial

def mostrar(numero, d):
    main = document.querySelector("main")
    if numero in TEMAS:
        main.innerHTML = pagina_tema(numero, d)
    else:
        main.innerHTML = leer("inicio.html")
    # se marca el tema en el menu
    for a in document.querySelectorAll("nav a"):
        if a.getAttribute("href") == "#" + numero:
            a.classList.add("actual")
        else:
            a.classList.remove("actual")


def tema_actual():
    return window.location.hash.replace("#", "")


def cambio_de_tema(evento):
    mostrar(tema_actual(), {})
    window.scrollTo(0, 0)


def al_enviar(evento):
    evento.preventDefault()   # para que no recargue la pagina
    d = {}
    for campo in evento.target.elements:
        if campo.name:
            d[campo.name] = campo.value
    mostrar(tema_actual(), d)


window.addEventListener("hashchange", create_proxy(cambio_de_tema))
document.addEventListener("submit", create_proxy(al_enviar))
mostrar(tema_actual(), {})
