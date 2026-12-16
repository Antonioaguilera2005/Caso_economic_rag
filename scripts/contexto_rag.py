"""Selección de evidencia literal y presupuesto medido con un tokenizador explícito."""

import json
from collections import defaultdict

try:
    from .fragmentacion import tokenizador
except ImportError:
    from fragmentacion import tokenizador

TOKENS_DOCUMENTALES = 9000
TOKENS_ENTRADA = 22000
BYTES_ENTRADA = 120000


def medir_tokens(objeto):
    texto = json.dumps(objeto, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return len(tokenizador().encode_ordinary(texto))


def indice_vecinos(documentos):
    grupos = defaultdict(list)
    for did, doc in documentos.items():
        if doc["tipo"] != "documental":
            continue
        for r in doc["referencias"]:
            if r.get("grupo_id"):
                grupos[(r["fuente_id"], r["grupo_id"])].append((int(r["inicio_grupo"]), did))
    vecinos = defaultdict(list)
    for filas in grupos.values():
        orden = sorted(set(filas))
        for i, (_, did) in enumerate(orden):
            for j in (i-1, i+1):
                if 0 <= j < len(orden) and orden[j][1] != did:
                    vecinos[did].append(orden[j][1])
    return {k: list(dict.fromkeys(v)) for k, v in vecinos.items()}


def empaquetar(candidatos, documentos, vecinos=None, max_tokens=TOKENS_DOCUMENTALES, max_pasajes=16):
    """Pasajes enteros; los vecinos se citan por separado y nunca se mezclan sus textos."""
    vecinos = vecinos or {}
    elegidos, vistos, textos_admitidos = [], set(), []
    admitidos = []

    def agregar(did, origen):
        if did in vistos or len(elegidos) >= max_pasajes:
            return False
        vistos.add(did)
        doc = documentos[did]
        if doc["tipo"] != "documental":
            return False
        normalizado = " ".join(doc["texto"].split())
        # La similitud alta no prueba duplicidad: una negación, cifra o fecha
        # diferente puede cambiar el significado. Solo omitir texto íntegramente
        # contenido en un pasaje ya admitido; nunca descartar un contexto mayor.
        if any(normalizado in t for t in textos_admitidos):
            return False
        e = {"evidencia_id": f"E{len(elegidos)+1:02d}", "tipo": "documental", "titulo": doc["titulo"],
             "texto": doc["texto"], "referencias": doc["referencias"]}
        if medir_tokens([*elegidos, e]) > max_tokens:
            return False
        elegidos.append(e)
        textos_admitidos.append(normalizado)
        admitidos.append({"documento_id": did, "motivo": origen})
        return True

    # Reservar espacio a los candidatos directos antes de completar frases con vecinos.
    principales = [r["documento_id"] for r in candidatos]
    for did in principales:
        if len(elegidos) >= max_pasajes-3:
            break
        agregar(did, "recuperado")
    for did in principales[:3]:
        for vecino in vecinos.get(did, []):
            agregar(vecino, "adyacente_mismo_grupo")
    for did in principales:
        agregar(did, "recuperado")
    return elegidos, {"tokenizador_medicion": tokenizador().name,
        "alcance_medicion": "Conteo exacto para cl100k_base; aproximación del contexto del modelo de chat, sin incluir su envoltorio interno.",
        "tokens_documentales": medir_tokens(elegidos), "limite_tokens_documentales": max_tokens,
        "pasajes": len(elegidos), "seleccion": admitidos}
