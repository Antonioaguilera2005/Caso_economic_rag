"""Publica la matriz de búsqueda a partir de los vectores completos; sin llamadas de API."""

import json

try:
    from .busqueda_semantica import construir
except ImportError:
    from busqueda_semantica import construir


if __name__ == "__main__":
    print(json.dumps(construir(), ensure_ascii=False, indent=2))
