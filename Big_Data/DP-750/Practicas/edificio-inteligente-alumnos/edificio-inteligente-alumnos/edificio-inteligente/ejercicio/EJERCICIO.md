# Ejercicio práctico (15 min): "¿Qué le pasa a este edificio?"

Vais a hacer de analistas de datos de un edificio con fallos escondidos. Se trabaja en parejas, con una terminal y un navegador.

| Tiempo | Qué hacer |
|---|---|
| 0:00-2:00 | Preparar y comprobar que funciona |
| 2:00-8:00 | **Parte 1.** Encontrar los fallos en los datos |
| 8:00-13:00 | **Parte 2.** Cambiar la configuración y ver qué pasa |
| 13:00-15:00 | Puesta en común |

## Preparación (2 min)

Necesitas Python 3.10 o superior y la carpeta `edificio-inteligente`. No hace falta internet ni instalar nada.

1. Abre una terminal **dentro** de esa carpeta.
2. Comprueba la versión: `python --version`. En Windows, si no funciona, usa `py` en lugar de `python` en todos los comandos.

## Parte 1. Encuentra los fallos en los datos (6 min)

Ejecuta:

```bash
python analitica.py --csv ejercicio/datos_ejercicio.csv
```

Lee el informe (primero la sección `[Calidad del dato]` y luego `[Anomalías de consumo]`) y contesta:

1. ¿Cuántas lecturas hay y cuántos días cubren? *(Pista: cabecera del informe.)*
18,048 lecturas, que cubren un periodo de 21 días.
2. Hay un **sensor atascado** (da siempre el mismo valor): ¿en qué zona, con qué valor y qué día?
En la zona de Oficinas, con un valor fijo de CO2 = 455.0 ppm, ocurrido el día 14/04 (de 08:00 a 16:55).
3. Hay dos zonas con la **climatización bloqueada en ON** (líneas `DERROCHE`): ¿cuáles y cuándo?
Las dos zonas marcadas como DERROCHE son:
Aula: del sábado 18/04 a las 00:00 al domingo 19/04 a las 23:55 (47.9 h).
Recepción: del sábado 11/04 a las 19:00 al domingo 12/04 a las 06:55 (11.9 h).
4. ¿Qué porcentaje del consumo total es derroche?
El 6.2% del consumo total (66 kWh de los 1,060 kWh totales).

Para verlo en gráfico, abre `informe.html`, que se acaba de crear en la carpeta. Las barras rojas son días con anomalía.

## Parte 2. Cambia la configuración y mira qué pasa (5 min)

El programa `experimento.py` simula 5 días del edificio y te dice cuánta energía gasta, cuánto CO₂ hay y cuántas horas se pasa mal de temperatura. Ejecuta estos tres comandos (tardan menos de un segundo cada uno) y rellena la tabla:

```bash
python experimento.py
python experimento.py --consigna 20
python experimento.py --co2-on 1100 --co2-off 900
```

| Comando | Energía (kWh) | Horas con CO₂ alto | Horas fuera de confort |
|---|---|---|---|
| sin opciones (consigna 22 °C) | | | |
| `--consigna 20` | | | |
| `--co2-on 1100 --co2-off 900` | | | |

Contesta:

5. ¿Cuánto se ahorra bajando la consigna de 22 a 20 °C, y qué se pierde a cambio?
Ahorro y coste de bajar la consigna a 20 °C:
Se ahorran 14.2 kWh de energía (baja de 283.9 kWh a 269.7 kWh).
Se pierde 1 hora de confort térmico (las horas ocupadas fuera de confort suben de 2.5 h a 3.5 h).
6. Ventilar menos también ahorra energía. ¿Por qué no es buena idea? Mira la columna de CO₂.
Por qué no es buena idea ventilar menos:
Aunque se ahorran 17.9 kWh (bajando de 283.9 kWh a 266.0 kWh), la calidad del aire empeora drásticamente: el tiempo con niveles de $\text{CO}_2$ superiores a 1000 ppm se dispara de apenas 0.2 horas a 42.9 horas, lo que provoca un ambiente viciado y perjudicial para el bienestar y la concentración de los ocupantes.

**Reto extra (si terminas antes):** prueba `--consigna 24` y `--consigna 18`. ¿Sube o baja la energía? ¿Y el confort? ¿Hay una consigna que te parezca mejor que las demás?

## Puesta en común (2 min)

Dos preguntas para toda la clase:

- ¿Qué fallo os ha costado más encontrar a simple vista, y cómo lo habría detectado el SCADA en tiempo real?
- Si fuerais el gestor del edificio, ¿qué regla de control cambiaríais primero y por qué?

## Qué entregar

Las respuestas 1 a 6 y la tabla rellena, en unas pocas líneas.
