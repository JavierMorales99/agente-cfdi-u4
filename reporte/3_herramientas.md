| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |
|---|---|---|---|---|
| listar_excepciones_pendientes | librería | 1 | — | Lista las excepciones de CFDI rechazadas por el SAT que siguen pendien |
| leer_excepcion | librería | 1 | folio | Lee UNA excepción por su folio (por ejemplo A-1001): datos de la factu |
| registrar_diagnostico | librería | 2 | folio, causa, correccion_propuesta, estado | Escribe en la cola la causa del rechazo, la corrección propuesta y el  |
| diagnosticar_cfdi | propia | 1 | folio | Diagnostica POR QUÉ el SAT rechazó un CFDI: cruza la factura con el ex |
| consultar_tipo_cambio | API | 1 | moneda, fecha | Consulta el tipo de cambio de USD o EUR a pesos mexicanos para una fec |
| enviar_solicitud_cliente | MCP | 3 | folio, destinatario, asunto, cuerpo | Envía por Gmail una solicitud de confirmación de datos fiscales al con |