# ✏️ SECCIÓN 1 · PROBLEMA Y ALCANCE (15 pts)  ·  archivo: p1_alcance.py

PROYECTO = {
    "nombre": "Agente de excepciones de CFDI en Aspel SAE",

    "situacion": ("En una manufacturera de menos de 50 empleados que factura con Aspel SAE, el SAT rechaza CFDI "
                  "por datos fiscales del receptor (régimen, CP, uso de CFDI, tipo de cambio) y cada rechazo cae en "
                  "una cola de pendientes."),
    "brecha": ("Aspel muestra el error, pero no la causa. El analista de sistemas es el único que diagnostica: "
               "cruza la factura con el expediente del cliente y con catálogos del SAT que cambian, y le toma en "
               "promedio 43.2 minutos por caso (línea base medida en la Unidad 3)."),
    "impacto": ("Con unas 12 excepciones al mes son cerca de 9 horas del único analista; mientras tanto la factura "
                "no se timbra, el cliente no recibe su CFDI y el cobro se retrasa."),
    "necesidad": ("Un agente que diagnostique cada rechazo con reglas verificables, deje la corrección propuesta en "
                  "la cola y pida al cliente el dato faltante solo con aprobación del analista."),

    "tareas": [
        ("Diagnostica cada excepción pendiente (cruza factura, expediente y catálogos SAT) y registra en la cola la "
         "causa, la corrección propuesta y el estado «diagnosticado»", False, ""),
        ("Para facturas en moneda extranjera, consulta el tipo de cambio de la fecha en Frankfurter y lo incluye en "
         "el diagnóstico", False, ""),
        ("Cuando el dato correcto no está en el expediente, envía por Gmail (Zapier MCP) una solicitud de "
         "confirmación al contacto registrado del cliente y deja la excepción en «esperando_cliente»", True,
         "El correo sale de la empresa y no se puede deshacer: si el destinatario o el contenido son incorrectos "
         "se filtran datos fiscales o se confunde al cliente."),
    ],

    "no_hace": [
        "No timbra, no cancela ni reemite CFDI, y no modifica Aspel SAE: el analista aplica la corrección.",
        "No marca excepciones como «resuelto».",
        "No escribe a nadie fuera del contacto registrado del cliente de la excepción ni envía CLABE o datos de otros clientes.",
        "No inventa tipos de cambio ni datos fiscales: si un servicio no responde, lo dice.",
    ],

    "requisitos_funcionales": [
        "Listar y leer las excepciones pendientes con el expediente del cliente.",
        "Diagnosticar la causa con reglas sobre catálogos SAT (herramienta propia).",
        "Consultar el tipo de cambio en una API REST (Frankfurter).",
        "Enviar la solicitud al cliente por Gmail mediante un servidor MCP en línea, solo con aprobación humana.",
        "Registrar causa, corrección y estado en la cola.",
    ],
    "requisitos_no_funcionales": [
        "Latencia: diagnóstico de una excepción en menos de 60 s con el modelo gratuito (la U3 tardaba 26–56 s).",
        "Costo: cero (Gemini nivel gratuito, Frankfurter sin llave, Zapier plan gratuito).",
        "Persistencia: pausar en la aprobación y recuperar el hilo aunque el proceso se reinicie.",
        "Seguridad: ninguna llave en el código; ninguna CLABE llega al modelo; datos 100 % sintéticos.",
    ],
}

ENLACE_REPO = "https://github.com/JavierMorales99/agente-cfdi-u4"
