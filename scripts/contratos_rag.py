"""Contratos de interpretación y redacción; no se acepta SQL ni una herramienta del LLM."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Contrato(BaseModel):
    # La API estricta exige todas las propiedades en required, aunque Python
    # permita un valor por defecto para leer respuestas históricas archivadas.
    model_config = ConfigDict(extra="forbid", json_schema_extra=lambda s: s.update(required=list(s.get("properties", {}))))


class Seleccion(Contrato):
    ficha_id: str
    territorio: str
    desde: str
    hasta: str
    sexo: str | None
    edad: str | None
    fuente_estadistica: str | None
    serie_id: str | None
    calcular_cambio: bool


class Interpretacion(Contrato):
    ruta: Literal["documental", "numerica", "mixta", "aclaracion", "sin_evidencia"]
    consultas: list[Seleccion] = Field(max_length=4)
    aclaracion: str
    motivo: str
    busquedas_documentales: list[str] = Field(default_factory=list, max_length=4)
    objetivos_respuesta: list[str] = Field(default_factory=list, max_length=6)


class Cita(Contrato):
    evidencia_id: str
    cita_literal: str = Field(min_length=12, max_length=900)


class SeleccionEvidencias(Contrato):
    documento_ids: list[str] = Field(max_length=12)
    aspectos_sin_respaldo: list[str] = Field(max_length=4)
    busquedas_adicionales: list[str] = Field(max_length=2)


class Afirmacion(Contrato):
    texto: str = Field(min_length=1, max_length=1600)
    citas: list[Cita] = Field(min_length=1, max_length=4)


class Redaccion(Contrato):
    estado: Literal["respondida", "parcial", "sin_evidencia", "aclaracion"]
    afirmaciones: list[Afirmacion] = Field(max_length=8)
    faltante: str
    pregunta_aclaracion: str
