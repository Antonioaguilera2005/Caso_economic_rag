"""Distingue falta de crédito, límites del proveedor y conexión; nunca expone su cuerpo."""

def fallo_antes_de_enviar(error):
    import httpx2
    from openai import APIConnectionError
    return isinstance(error,APIConnectionError) and isinstance(error.__cause__,(httpx2.ConnectError,httpx2.ConnectTimeout))

def diagnosticar(error):
    cuerpo=getattr(error,"body",None)
    if isinstance(cuerpo,dict) and isinstance(cuerpo.get("error"),dict):cuerpo=cuerpo["error"]
    codigo=cuerpo.get("code") if isinstance(cuerpo,dict) else getattr(error,"code",None)
    estado=getattr(error,"status_code",None)
    if codigo=="credit_balance_exhausted":
        return {"tipo":"saldo_insuficiente","codigo":"credit_balance_exhausted","error":"Se ha agotado el saldo de OpenAI. Recarga la API y vuelve a enviar tu pregunta.","http":503}
    if codigo in {"insufficient_quota","billing_hard_limit_reached"}:
        return {"tipo":"saldo_insuficiente","codigo":codigo,"error":"OpenAI indica saldo o cuota insuficiente. Revisa el crédito y los límites de la cuenta antes de continuar.","http":503}
    if codigo in {"organization_spend_limit_exceeded","project_spend_limit_exceeded","api_key_spend_limit_exceeded","organization_usage_limit_exceeded"}:
        return {"tipo":"limite_proveedor","codigo":codigo,"error":"OpenAI ha alcanzado un límite de gasto o uso de la cuenta, proyecto o clave. Revisa ese límite; una recarga puede no resolverlo.","http":503}
    if estado==429:
        return {"tipo":"limite_temporal","codigo":codigo or "rate_limit","error":"OpenAI está limitando temporalmente la frecuencia de solicitudes. Espera un momento antes de volver a enviar la pregunta.","http":503}
    if estado==401:
        return {"tipo":"autenticacion","codigo":"authentication","error":"OpenAI ha rechazado la clave configurada. Revisa OPENAI_API_KEY en el archivo .env.","http":502}
    return {"tipo":"error_proveedor","codigo":codigo or "api_error","error":f"OpenAI devolvió HTTP {estado}. La consulta no se ha completado y no se ha repetido automáticamente.","http":502}
