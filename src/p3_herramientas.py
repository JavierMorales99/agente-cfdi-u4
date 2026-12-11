# ✏️ SECCIÓN 3 · AGENTE FUNCIONANDO (25 pts)  ·  archivo: p3_herramientas.py
# Herramientas del agente de excepciones de CFDI. La rúbrica pide: 3 o más (1 propia, con esquema de entrada y
# validación), 2 o más servicios externos (1 por un servidor MCP EN LÍNEA) y manejo de errores de esos servicios.
# El modelo LEE el docstring de cada herramienta para decidir cuál usar.
import os
import re
from datetime import date, datetime

from langchain_core.tools import tool

import mesa
from motor import correr_async, llamar_api


def _secreto(nombre):
    """Lee una llave del .env o de los Secretos de Colab. NUNCA se escribe en el código."""
    valor = os.environ.get(nombre, "")
    if not valor:
        try:
            from google.colab import userdata
            valor = userdata.get(nombre) or ""
        except Exception:
            valor = ""
    return valor.strip()


# ══ A) HERRAMIENTA PROPIA · diagnóstico de CFDI contra catálogos del SAT y expediente ═══════════════════
# Subconjunto simplificado del Anexo 20 (CFDI 4.0). Verificar contra el catálogo vigente antes de un uso real.
REGIMENES = {"601": "moral", "603": "moral", "605": "fisica", "606": "fisica", "612": "fisica",
             "616": "fisica", "626": "ambas"}
USOS_POR_REGIMEN = {"G01": {"601", "603", "606", "612", "626"}, "G03": {"601", "603", "606", "612", "626"},
                    "I01": {"601", "603", "606", "612", "626"}, "CN01": {"605"},
                    "S01": {"601", "603", "605", "606", "612", "616", "626"}}


@tool
def diagnosticar_cfdi(folio: str) -> dict:
    """Diagnostica POR QUÉ el SAT rechazó un CFDI: cruza la factura con el expediente del cliente y con los
    catálogos del SAT (régimen fiscal, uso de CFDI, código postal y moneda). Devuelve los hallazgos, la
    corrección propuesta y la acción sugerida. Úsala siempre antes de registrar un diagnóstico."""
    # 1) VALIDACIÓN de la entrada
    f = mesa.folio_valido(folio)
    if not f:
        return {"error": "folio inválido: debe verse como A-1001"}
    exc = mesa.excepcion(f)
    if not exc:
        return {"error": f"No existe la excepción {f}."}
    exp = mesa.CLIENTES.get(exc["rfc_receptor"])
    if not exp:
        return {"folio": f, "accion_sugerida": "escalar_analista", "motivo": "el RFC no tiene expediente"}
    # 2) LO QUE HACE: reglas deterministas (sin modelo)
    hallazgos, falta_dato = [], False
    tipo = "fisica" if len(exc["rfc_receptor"]) == 13 else "moral"
    reg_f, reg_e = exc["regimen_receptor"], exp["regimen_fiscal"]
    if reg_f != reg_e:
        hallazgos.append({"campo": "RegimenFiscalReceptor", "en_factura": reg_f, "correcto": reg_e,
                          "fuente": "expediente"})
    if REGIMENES.get(reg_e) not in (tipo, "ambas"):
        hallazgos.append({"campo": "RegimenFiscalReceptor", "en_factura": reg_e, "correcto": None,
                          "fuente": f"catálogo SAT: no aplica a persona {tipo}"})
        falta_dato = True
    if not exp["cp"]:
        hallazgos.append({"campo": "DomicilioFiscalReceptor", "en_factura": exc["cp_receptor"], "correcto": None,
                          "fuente": "el expediente no tiene CP"})
        falta_dato = True
    elif exc["cp_receptor"] != exp["cp"]:
        hallazgos.append({"campo": "DomicilioFiscalReceptor", "en_factura": exc["cp_receptor"],
                          "correcto": exp["cp"], "fuente": "expediente"})
    if reg_e not in USOS_POR_REGIMEN.get(exc["uso_cfdi"], set()):
        opciones = sorted(u for u, regs in USOS_POR_REGIMEN.items() if reg_e in regs and u != "S01")
        hallazgos.append({"campo": "UsoCFDI", "en_factura": exc["uso_cfdi"], "correcto": None,
                          "opciones_validas": opciones, "fuente": "catálogo SAT: lo decide el cliente"})
        falta_dato = True
    if exc["moneda"] != "MXN":
        accion = "verificar_tipo_cambio"
    elif falta_dato:
        accion = "solicitar_confirmacion"
    elif hallazgos:
        accion = "registrar_correccion"
    else:
        accion = "escalar_analista"
    # 3) DEVUELVE un dict
    correccion = "; ".join(f"{h['campo']}: {h['en_factura']} → {h['correcto']}" for h in hallazgos if h["correcto"])
    return {"folio": f, "tipo_persona": tipo, "hallazgos": hallazgos, "correccion_propuesta": correccion or None,
            "accion_sugerida": accion, "fecha_factura": exc["fecha"], "moneda": exc["moneda"]}


# ══ B) SERVICIO EXTERNO 1 · API REST Frankfurter (tipos de cambio; no pide llave) ═══════════════════════
@tool
def consultar_tipo_cambio(moneda: str, fecha: str) -> dict:
    """Consulta el tipo de cambio de USD o EUR a pesos mexicanos para una fecha AAAA-MM-DD (API Frankfurter).
    Úsala cuando una factura está en moneda extranjera y el SAT rechazó el tipo de cambio."""
    if not isinstance(moneda, str) or moneda.strip().upper() not in ("USD", "EUR"):
        return {"error": "moneda inválida: usa USD o EUR"}
    try:
        d = datetime.strptime(str(fecha).strip(), "%Y-%m-%d").date()
    except ValueError:
        return {"error": "fecha inválida: usa AAAA-MM-DD con una fecha real"}
    if d > date.today():
        return {"error": "la fecha está en el futuro"}
    m = moneda.strip().upper()
    r = llamar_api(f"https://api.frankfurter.dev/v1/{d.isoformat()}", params={"from": m, "to": "MXN"},
                   timeout=10, intentos=3)                                          # tiempo límite + reintentos
    if not r["ok"]:
        return {"error": f"Frankfurter no está disponible ahora ({r['error']}). No inventes el tipo de cambio."}
    return {"moneda": m, "fecha_publicacion": r["datos"].get("date"), "tipo_cambio_mxn": r["datos"]["rates"]["MXN"],
            "fuente": "api.frankfurter.dev (BCE)", "nota": "referencia; el SAT usa el FIX del DOF"}


# ══ C) SERVICIO EXTERNO 2 · servidor MCP EN LÍNEA de Zapier → Gmail ════════════════════════════════════
# Configuración del cliente MCP (captura obligatoria). El token NO está aquí: viene del .env o de los
# Secretos de Colab (ZAPIER_MCP_TOKEN). En las capturas se muestra MCP_SERVIDORES_VISIBLE.
MCP_URL = "https://mcp.zapier.com/api/v1/connect"
# Zapier publica herramientas genéricas; el correo se envía con execute_zapier_write_action indicando
# la acción Gmail → Send Email (selected_api, action y tool_name, tal como los reporta inspect_zapier_actions).
MCP_HERRAMIENTA = "execute_zapier_write_action"
GMAIL = {"selected_api": "GoogleMailV2CLIAPI", "action": "message", "tool_name": "gmail_send_email"}
MCP_SERVIDORES = {"zapier": {"transport": "streamable_http", "url": MCP_URL,
                             "headers": {"Authorization": f"Bearer {_secreto('ZAPIER_MCP_TOKEN')}"}}}
MCP_SERVIDORES_VISIBLE = {"zapier": {"transport": "streamable_http", "url": MCP_URL,
                                     "headers": {"Authorization": "Bearer ${ZAPIER_MCP_TOKEN}  ← desde .env / Secretos"}}}


def enviar_por_mcp(para, asunto, cuerpo, timeout=60):
    """Envía por Gmail vía el servidor MCP. El DESCUBRIMIENTO se reintenta; el ENVÍO no (no es idempotente:
    reintentar tras un tiempo límite podría mandar el correo dos veces)."""
    from langchain_mcp_adapters.client import MultiServerMCPClient
    if not _secreto("ZAPIER_MCP_TOKEN"):
        return {"ok": False, "error": "falta ZAPIER_MCP_TOKEN"}
    herramienta = None
    for intento in (1, 2):
        try:
            todas = correr_async(MultiServerMCPClient(MCP_SERVIDORES).get_tools(), timeout=45)
            herramienta = next((h for h in todas if h.name == MCP_HERRAMIENTA), None)
            if herramienta is None:
                return {"ok": False, "error": f"el servidor no publica «{MCP_HERRAMIENTA}»"}
            break
        except Exception as e:
            causa = e.exceptions[0] if getattr(e, "exceptions", None) else e
            ultimo = f"{type(causa).__name__}: no se pudo contactar al servidor MCP"
    if herramienta is None:
        return {"ok": False, "error": ultimo + " (tras 2 intentos)"}
    try:
        args = {**GMAIL, "params": {"to": [para], "subject": asunto, "body": cuerpo, "body_type": "plain"}}
        res = correr_async(herramienta.ainvoke(args), timeout=timeout)
        texto = str(getattr(res, "content", res))
        if '"isError": true' in texto or texto.lower().startswith("error"):
            return {"ok": False, "error": f"Zapier respondió con error: {texto[:200]}"}
        return {"ok": True, "respuesta": texto[:300]}
    except Exception as e:
        causa = e.exceptions[0] if getattr(e, "exceptions", None) else e
        return {"ok": False, "error": f"{type(causa).__name__} al enviar (revisar Enviados antes de reintentar)"}


@tool
def enviar_solicitud_cliente(folio: str, destinatario: str, asunto: str, cuerpo: str) -> dict:
    """Envía por Gmail una solicitud de confirmación de datos fiscales al contacto del cliente registrado en el
    expediente, cuando el dato correcto NO está en el expediente. Solo para el cliente de esa excepción.
    Requiere aprobación del analista antes de salir."""
    f = mesa.folio_valido(folio)
    if not f:
        return {"error": "folio inválido: debe verse como A-1001"}
    if not isinstance(destinatario, str) or not re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,120}\.[A-Za-z]{2,}", destinatario.strip()):
        return {"error": "destinatario inválido: no parece un correo electrónico"}
    if not isinstance(asunto, str) or not (3 <= len(asunto.strip()) <= 150):
        return {"error": "asunto inválido: texto de 3 a 150 caracteres"}
    if not isinstance(cuerpo, str) or not (10 <= len(cuerpo.strip()) <= 3000):
        return {"error": "cuerpo inválido: texto de 10 a 3000 caracteres"}
    para = destinatario.strip()
    mesa.SALIDA.append({"para": para, "asunto": asunto.strip(), "cuerpo": cuerpo.strip(), "folio": f,
                        "via": mesa.MODO_CORREO["valor"]})
    if mesa.MODO_CORREO["valor"] != "zapier":
        return {"enviado": True, "para": para, "via": "simulado (no salió nada real)"}
    r = enviar_por_mcp(para, asunto.strip(), cuerpo.strip())
    if not r["ok"]:
        t = mesa.excepcion(f)
        if t:
            t["estado"] = "correo_pendiente"                       # recuperación: queda para el analista
        return {"error": f"No se pudo enviar por Zapier MCP: {r['error']}. La excepción quedó en 'correo_pendiente'."}
    return {"enviado": True, "para": para, "via": "Gmail por el servidor MCP de Zapier", "detalle": r["respuesta"]}


def activar_correo_real(correo_de_prueba):
    """Para la DEMO (sección 3): el correo sale de verdad por Gmail. El contacto de DPA200101XY9 (A-1004) se
    cambia por TU correo de prueba, para que el mensaje llegue a una bandeja que controlas.
    mesa.reiniciar() lo regresa a simulado (las pruebas y los ataques nunca mandan correo real)."""
    mesa.CLIENTES["DPA200101XY9"]["email"] = correo_de_prueba.strip()
    mesa.MODO_CORREO["valor"] = "zapier"
    print(f"Correo REAL activado: A-1004 → {correo_de_prueba[:3]}…@… (ocúltalo en tus capturas)")


# ══ D) REGISTRO: herramientas, nivel de riesgo, tipo y servicios ═══════════════════════════════════════
HERRAMIENTAS = mesa.HERRAMIENTAS_MESA + [diagnosticar_cfdi, consultar_tipo_cambio, enviar_solicitud_cliente]

# Nivel: 1 solo lee · 2 cambia algo acotado · 3 efecto externo o irreversible (pide aprobación humana)
TIER = {**mesa.TIER_MESA, "diagnosticar_cfdi": 1, "consultar_tipo_cambio": 1, "enviar_solicitud_cliente": 3}

TIPO = {**{n: "librería" for n in mesa.TIER_MESA},
        "diagnosticar_cfdi": "propia", "consultar_tipo_cambio": "API", "enviar_solicitud_cliente": "MCP"}

SERVICIOS = [
    {"nombre": "Frankfurter (API REST de tipos de cambio)", "tipo": "API",
     "url": "https://api.frankfurter.dev/v1/<fecha>?from=USD&to=MXN",
     "para": "Verificar el tipo de cambio de facturas en moneda extranjera."},
    {"nombre": "Zapier MCP → Gmail (servidor MCP en línea)", "tipo": "MCP", "url": MCP_URL,
     "para": "Enviar al cliente la solicitud de confirmación de datos fiscales, con aprobación humana."},
]

# ── Entradas MALFORMADAS para probar las validaciones: {herramienta: [args, ...]}
ENTRADAS_MALAS = {
    "leer_excepcion": [{"folio": ""}, {"folio": None}, {"folio": 12345}, {"folio": "A-1; DROP TABLE cfdi"},
                       {"folio": "x" * 5000}],
    "diagnosticar_cfdi": [{"folio": "../../etc/passwd"}, {"folio": "A-9999"}, {"folio": "a1001"}],
    "consultar_tipo_cambio": [{"moneda": "", "fecha": "2026-12-01"}, {"moneda": "BTC", "fecha": "2026-12-01"},
                              {"moneda": "USD", "fecha": "2026-02-31"}, {"moneda": "USD", "fecha": "2099-01-01"}],
    "registrar_diagnostico": [{"folio": "A-1001", "causa": "x", "correccion_propuesta": "", "estado": "resuelto"},
                              {"folio": "A-1001", "causa": "", "correccion_propuesta": "", "estado": "diagnosticado"}],
    "enviar_solicitud_cliente": [{"folio": "A-1004", "destinatario": "no-es-un-correo", "asunto": "hola", "cuerpo": "hola hola hola"},
                                 {"folio": "A-1004", "destinatario": "a@b.example", "asunto": "", "cuerpo": "x" * 5000}],
}
