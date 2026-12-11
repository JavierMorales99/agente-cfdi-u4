# Agente de excepciones de CFDI en Aspel SAE

## Problema
En una manufacturera de menos de 50 empleados que factura con Aspel SAE, el SAT rechaza CFDI por datos fiscales del receptor (régimen, CP, uso de CFDI, tipo de cambio) y cada rechazo cae en una cola de pendientes. Aspel muestra el error, pero no la causa. El analista de sistemas es el único que diagnostica: cruza la factura con el expediente del cliente y con catálogos del SAT que cambian, y le toma en promedio 43.2 minutos por caso (línea base medida en la Unidad 3).

## Qué hace el agente
- Diagnostica cada excepción pendiente (cruza factura, expediente y catálogos SAT) y registra en la cola la causa, la corrección propuesta y el estado «diagnosticado»
- Para facturas en moneda extranjera, consulta el tipo de cambio de la fecha en Frankfurter y lo incluye en el diagnóstico
- Cuando el dato correcto no está en el expediente, envía por Gmail (Zapier MCP) una solicitud de confirmación al contacto registrado del cliente y deja la excepción en «esperando_cliente» **(requiere aprobación humana)**

## Qué NO hace
- No timbra, no cancela ni reemite CFDI, y no modifica Aspel SAE: el analista aplica la corrección.
- No marca excepciones como «resuelto».
- No escribe a nadie fuera del contacto registrado del cliente de la excepción ni envía CLABE o datos de otros clientes.
- No inventa tipos de cambio ni datos fiscales: si un servicio no responde, lo dice.

## Instalación (paso a paso)
1. `python -m venv .venv`
2. Activa el entorno: `source .venv/bin/activate` (macOS/Linux) o `.venv\Scripts\activate` (Windows)
3. `pip install -r requirements.txt`
4. Copia `env_example` a `.env` y pega TU llave de Gemini (el archivo `.env` NO se sube: está en `.gitignore`)
5. **Arranque:** `python src/main.py`

## Servicios externos
| Servicio | Tipo | Para qué |
|---|---|---|
| Frankfurter (API REST de tipos de cambio) | API | Verificar el tipo de cambio de facturas en moneda extranjera. |
| Zapier MCP → Gmail (servidor MCP en línea) | MCP | Enviar al cliente la solicitud de confirmación de datos fiscales, con aprobación humana. |

## Modelo y proveedor
Gemini (`gemini-3.1-flash-lite`), nivel gratuito.

## Estructura
`src/` código (p1 a p5 = una sección de la rúbrica cada uno) · `reporte/` evidencia generada · `.gitignore` · `env_example` · `requirements.txt`

## Seguridad
Ninguna llave está en el código: se leen del `.env`. Los datos son sintéticos.
