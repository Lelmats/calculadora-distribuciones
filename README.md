# Calculadora de distribuciones

Proyecto de la materia de Probabilidad y Estadística (MOCA).

Página: https://lelmats.github.io/calculadora-distribuciones/

Calcula probabilidades, percentiles y medidas de 16 temas: distribuciones discretas
(binomial, Poisson, hipergeométrica, ...), continuas (normal, exponencial, uniforme, ...)
y medidas de los datos (media, mediana, moda, cuantiles, asimetría y curtosis).

## Cómo funciona

- `index.html`: el menú y la página.
- `html/`: un archivo por tema con su texto, fórmulas y campos. Los resultados van en huecos como `{{grafica}}`.
- `probabilidad.py`: las cuentas con scipy, numpy y matplotlib. Llena los huecos del html.
- `pyscript.toml`: las librerías y los archivos que necesita Python.

Python corre dentro del navegador con [PyScript](https://pyscript.net), por eso la primera vez tarda unos segundos en cargar.

## Correrlo en tu computadora

```
python -m http.server 8000
```

y abrir http://localhost:8000
