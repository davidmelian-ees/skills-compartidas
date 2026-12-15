# Anonimizar en una app que usa IA

- Anonimiza en el servidor, en el único módulo que llama al modelo, para que ninguna llamada se lo salte. Incluye embeddings, adjuntos, historial y resultados de herramientas.
- Envía solo los campos necesarios: lo que no se manda no hay que limpiarlo.
- El mapa vive en memoria durante la petición. Restaura los valores en la respuesta, justo antes de mostrarla. En streaming, una marca puede llegar partida: espera a tenerla completa.
- Los logs y el registro de consumo guardan el texto anonimizado, o ninguno.
- Si la anonimización falla, la llamada no se hace.
- Con un modelo local se puede omitir. Decídelo por configuración del modelo, y que el valor por defecto sea anonimizar: si hay un modelo de reserva en la nube, esa llamada sí se anonimiza.
- Tests: que cada tipo de dato no aparezca en lo que se envía, y que la respuesta vuelva con los valores correctos.

El script sirve de punto de partida, pero no reconoce nombres en texto libre. Para eso hace falta un detector
de entidades que se ejecute en infraestructura propia.
