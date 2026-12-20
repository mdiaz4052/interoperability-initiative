# Interoperability Initiative · Guía en español

Si Puerto Rico ingresara a la Unión como estado, ¿qué disposiciones habría que revisar, a quién le correspondería actuar y cuáles podrían quedarse como están?

El proyecto organiza el análisis disposición por disposición. Queremos que una persona pueda ir desde una observación hasta la página de la ley, leer el contexto y cuestionar la interpretación. Una diferencia puede surgir de la definición de un programa, de una ley local, de un reglamento o de una decisión judicial. Hay que identificar el fundamento de cada una.

## Empieza por dos ejemplos

1. Abre el [informe de legislación](../examples/legislation.md). En la Ley 64-2021, el artículo 2 remite a dos secciones del título 42 federal. En la primera, busca cómo se define *State* y qué salvedad acompaña esa definición.
2. Busca *50 States* en el mismo informe. La disposición sobre el SSI usa una definición geográfica que se escaparía de una búsqueda limitada a *Puerto Rico*.
3. Lee la [ficha de análisis](../examples/review.md). Distingue el texto observado, lo que falta por investigar y quién podría actuar bajo un supuesto de admisión específico.

El ejemplo usa extractos de publicaciones de 2024. Queda por verificar la vigencia aplicable a cada fecha de análisis. Las cifras de [GAO-14-31](../benchmarks/gao-14-31/) pertenecen al ejercicio histórico de 2014.

## Desde los documentos originales

El [informe de M1](../research/m1/evidence.md) muestra las dos citas del artículo 2 extraídas del PDF de la OGP revisado el 29 de agosto de 2024. La copia archivada conserva la referencia a 1 L.P.R.A. § 882. La búsqueda federal también encontró la definición geográfica del SSI sin exigir que apareciera el nombre de Puerto Rico. La [guía de fuentes](sources.md#reproduce-m1) explica cómo repetir la extracción y el [informe de resultados](m1-results.md) documenta las diferencias entre ediciones.

## Cómo repetirlo

Desde la carpeta principal del repositorio, con Python 3.11 o posterior, ejecuta estos comandos. En Windows también puedes usar `py -3` si apunta a una versión compatible.

```sh
python -m interop scan examples/legislation.json
python -m interop scan examples/legislation.json --json
python -m interop scan examples/claims.json --profile claims
python -m unittest discover -s tests -v
```

El informe en Markdown facilita la lectura. El JSON guarda las posiciones exactas en el texto de entrada y una huella digital de cada extracto. El programa funciona sin conexión y sin claves de servicios externos.

El [ejemplo de reivindicaciones](../examples/claims.md) usa textos ficticios. Una sonda aguas abajo y otra aguas arriba comparten vocabulario, pero la ubicación cambia la relación técnica. También incluimos una descripción que niega la presencia del sensor. Conservar esas diferencias es parte del diseño.

## Cómo aportar

Puedes aportar una referencia pública con fecha, página o inciso, explicar qué encontró el programa y qué debió encontrar. Usa la [plantilla de revisión](review-template.md) para proponer una interpretación o impugnarla. Aceptamos aportaciones en español e inglés. Evita incluir documentos confidenciales o material de acceso restringido.

La [hoja de ruta](roadmap.md) detalla cómo validar los originales, ampliar la muestra y comparar resultados históricos sin confundirlos con las normas vigentes.
