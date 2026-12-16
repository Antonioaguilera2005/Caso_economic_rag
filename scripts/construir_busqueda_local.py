"""Construye el índice léxico completo. No llama a OpenAI."""

import json

try:
    from .busqueda_local import construir
    from .construir_csv_maestro import PROCESADOS
    from .construir_json_maestro import guardar_json
except ImportError:
    from busqueda_local import construir
    from construir_csv_maestro import PROCESADOS
    from construir_json_maestro import guardar_json


if __name__ == "__main__":
    resultado = construir()
    guardar_json(PROCESADOS / "control_busqueda_local.json", resultado)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
