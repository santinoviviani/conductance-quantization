# Cuantización de la conductancia en nanocontactos de cobre

[English version](README.md)

Cuando un cable metálico se afina hasta tener apenas unos pocos átomos, su conductancia eléctrica deja de cambiar de forma continua. Pasa a moverse por escalones, cada uno del tamaño del cuanto de conductancia $G_0 = 2e^2/h \approx 77.5\ \mathrm{\mu S}$ (una resistencia de unos 12,9 kΩ), porque los electrones solo pueden cruzar el contacto por una cantidad entera de canales. Es una de las formas más directas de ver la mecánica cuántica en una medición eléctrica, y normalmente requiere temperaturas criogénicas.

Hay un truco para verlo a temperatura ambiente: tocar dos cables de cobre y separarlos muchas veces por segundo. Durante unos microsegundos, justo antes de separarse, el contacto entre ellos tiene apenas unos átomos de ancho. En este proyecto de laboratorio armamos el montaje para hacerlo, incluido el amplificador de bajo ruido necesario para medir corrientes de unos pocos microamperes, y registramos cómo cae la conductancia a medida que el contacto se rompe.

El experimento fue parte de *Laboratorio 4* (Licenciatura en Ciencias Físicas, Universidad de Buenos Aires) en diciembre de 2025, y lo hice junto con mi compañero de laboratorio Lucas Virzi; trabajamos los dos en todas las etapas. En 2026 lo retomé y encontré dos problemas en nuestro análisis: al histograma le faltaba un factor de calibración, y el amplificador oscilaba justo en el rango donde debería aparecer el escalón más importante. También simulé qué hubiera hecho falta para ver los escalones con claridad ([ver más abajo](#revisión-del-proyecto-en-2026)). En resumen: vimos que la conductancia cae por escalones planos cuando el contacto se rompe, pero con los datos que quedaron no podemos confirmar que esos escalones sean múltiplos exactos de $G_0$, y muy probablemente un cambio chico en el amplificador hubiera alcanzado para mostrarlo.

![Trazas del osciloscopio convertidas a unidades de G0](figures/traces_in_g0.png)

## Montaje

![Diagrama de bloques del montaje](figures/setup_diagram.png)

Uno de los cables de cobre está fijo y el otro va montado sobre un oscilador mecánico (*wave driver*), que un generador de funciones mueve a 15 Hz con una amplitud de 5 Vpp, de modo que los cables se tocan y se separan una y otra vez. Esos valores los encontramos probando: por debajo de 10 Hz los contactos duraban demasiado y no se veían escalones, y por encima de 20 Hz la vibración metía demasiado ruido. El osciloscopio se dispara con el mismo generador de funciones, para que cada barrido capture el momento en que el contacto se forma y se rompe. Registramos 40 barridos de 500 µs, con 2000 puntos cada uno. Todo el montaje está dentro de una jaula de Faraday.

![Circuito: divisor resistivo y conversor corriente-tensión](figures/circuit.png)

Un divisor resistivo alimentado con una batería de 9 V aplica $V = 20\ \mathrm{mV}$ sobre el contacto. Usamos baterías porque las fuentes del laboratorio metían demasiado ruido. La corriente que pasa por el contacto, de unos pocos microamperes, entra a un conversor corriente-tensión armado con un OP-07, un operacional de bajo ruido, y una resistencia de realimentación $R_f = 100\ \mathrm{k\Omega}$, así que $1\ \mathrm{\mu A}$ sale como $0.1\ \mathrm{V}$. Los capacitores de 1 µF en las entradas de alimentación del operacional filtran el ruido de las baterías.

## Del voltaje a la conductancia

La corriente es $I = V_{out}/R_f$ y la conductancia $G = I/V$, así que en unidades del cuanto

$$\frac{G}{G_0} = \frac{V_{out}}{R_f\ V\ G_0}$$

Con nuestros valores, un cuanto da $V_{out} = R_f\ V\ G_0 \approx 0.155\ \mathrm{V}$ en el osciloscopio.

## Qué hizo el informe original

Armamos un histograma con todos los puntos de los 40 barridos, donde los escalones de las trazas aparecen como picos, y ajustamos una gaussiana a cada pico. Los encontramos en 0,46, 0,84 y 1,13 en lo que rotulamos como unidades de $G_0$:

![Histograma del informe original](figures/histogram_original.png)

Los picos no estaban separados por un cuanto, así que atribuimos la diferencia a una resistencia en serie con el contacto y la corregimos con $G_c = (G^{-1} - X)^{-1}$, ajustando $X$ para que los picos cayeran en 1, 2 y 3. Eso dio $X = 0.563/G_0$ y un cuanto corregido de $0.93\ G_0$. El [informe original](report/original_2025/informe_original_2025.pdf) queda en el repositorio.

## Revisión del proyecto en 2026

Los datos crudos del osciloscopio se perdieron, así que digitalicé el histograma y las tres trazas de ejemplo a partir de las figuras del informe ([`tools/digitize.py`](tools/digitize.py), resultados en [`data/digitized`](data/digitized)). Como control, el histograma digitalizado suma unos 84.600 puntos, cerca de los 80.000 que deberían dar 40 barridos de 2000 puntos. El análisis completo está en [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb), en inglés.

### El factor de calibración que faltaba

El histograma va de −0,4 a 1,25, el mismo rango que el voltaje del osciloscopio en volts, y sus picos caen en los voltajes de los escalones. Se armó con $V_{out}$ directamente, sin dividir por $0.155\ \mathrm{V}$. Aplicando el factor, los escalones de las tres corridas (azul, naranja y verde en la figura del principio) quedan en 7,2–7,7 $G_0$ cuando el contacto empieza a romperse y en 3,3–4,1 $G_0$ después, y los picos del histograma pasan a estar en unos 3,3, 5,5 y 7,3 $G_0$:

![Histograma con la calibración aplicada](figures/histogram_in_g0.png)

No son números enteros, y las caídas entre escalones son saltos de varios cuantos de una vez. Esto también explica la resistencia en serie: $X = 0.563/G_0$ equivale a 7,3 kΩ, cuando la resistencia de salida del divisor es de 39 Ω. El ajuste estaba absorbiendo el error de escala, no una resistencia real. Mi implementación del ajuste reproduce el $X$ y los picos corregidos del informe, pero no el valor final de $0.93\ G_0$.

### Una oscilación tapa el primer escalón

![Señal después de que se abre el contacto, y su espectro](figures/open_contact_oscillation.png)

Mientras los cables se tocan, el ruido es de unos 10 mV, menos de una décima de cuanto. Apenas el contacto se abre aparece una oscilación limpia de unos 280 kHz y ±0,15 V, es decir ±1 $G_0$. El último escalón antes de que el contacto se rompa, el de $1\ G_0$, tiene justo el tamaño de esa oscilación, así que en estas trazas no se puede ver.

Esto parece la inestabilidad clásica de un conversor corriente-tensión. Mientras el contacto está cerrado, los 39 Ω del divisor en la entrada mantienen estable al amplificador. Cuando se abre, solo queda la capacidad de entrada $C_{in}$, y el circuito oscila a aproximadamente

$$f \approx \sqrt{\frac{GBW}{2\pi R_f C_{in}}}$$

donde $GBW \approx 0.6\ \mathrm{MHz}$ es el producto ganancia-ancho de banda del OP-07. Alcanza con una capacidad de entrada de unos 12 pF, la de un cable corto más la del operacional, para que dé 280 kHz. Un capacitor de unos 6 pF en paralelo con $R_f$ muy probablemente la hubiera eliminado, manteniendo ancho de banda suficiente para escalones que duran microsegundos. Sin el circuito no lo puedo confirmar.

### Qué hubiera hecho falta: una simulación

Escribí un modelo ([`src/conductance_model.py`](src/conductance_model.py), con [tests](tests/)) que rompe un contacto en escalones de cuantos enteros, pasa la traza por la misma electrónica (tensión aplicada, amplificador, ruido y oscilación) y arma el histograma. Los parámetros del contacto los elegí para que las trazas simuladas se parezcan a las medidas; no son mediciones.

![Trazas medidas y simuladas](figures/simulated_vs_measured_traces.png)

Con la electrónica tal como la armamos, la oscilación convierte el pico del contacto abierto en una banda que llega a ±1 $G_0$, y su borde cae justo sobre el pico de $1\ G_0$. Sacando la oscilación, el pico aparece incluso con 20 mV, porque el ruido que queda es chico. Subir la tensión a 80 mV, lo máximo que puede dar el divisor con una batería de 9 V, también ayuda, porque la oscilación sigue igual en volts mientras que un cuanto pasa a valer 0,62 V.

![Histogramas simulados para cuatro versiones de la electrónica](figures/simulated_histograms.png)

Una vez que no hay oscilación, la cantidad de barridos define con qué precisión se ubica el pico de $1\ G_0$: unos ±0,05 $G_0$ con 40 barridos y ±0,02 $G_0$ con 100 a 200, la cantidad que recomendaba el informe.

![Incertidumbre del pico de 1 G0 en función de la cantidad de barridos](figures/sweeps_needed.png)

¿Qué se puede afirmar, entonces? Vimos que la conductancia cae por escalones planos durante unos microsegundos a medida que el contacto se rompe, que es lo que hace un contacto de unos pocos átomos. Lo que los datos que quedaron no pueden mostrar es que esos escalones sean múltiplos enteros de $G_0$. Para eso, primero hacía falta que el amplificador fuera estable; la cantidad de barridos venía después. El [informe revisado](report/informe.pdf) (también en [inglés](report/report_en.pdf)) incluye estas correcciones.

## Limitaciones

- No hay datos crudos; todo sale de tres trazas de ejemplo y un histograma digitalizados del informe.
- La explicación de la oscilación es una estimación basada en valores típicos del OP-07; el circuito ya no está disponible para comprobarla.
- El modelo del contacto es simple a propósito (escalones de uno o dos cuantos, dispersión gaussiana de cada escalón) y sus parámetros se ajustaron a ojo.

## Referencias

1. R. Landauer, *Spatial variation of currents and fields due to localized scatterers in metallic conduction*, IBM J. Res. Dev. **1**, 223 (1957).
2. P. García-Mochales y P. A. Serena, *Disorder as origin of residual resistance in nanowires*, Phys. Rev. Lett. **79**, 2316 (1997).
3. D. F. Holcomb, *Quantum electrical transport in samples of limited dimensions*, Am. J. Phys. **67**, 278 (1999).
4. J. L. Costa-Krämer, N. García y H. Olin, *Conductance quantization histograms of gold nanowires at 4 K*, Phys. Rev. B **55**, 12910 (1997).
5. E. L. Foley, D. Candela, K. M. Martini y M. T. Tuominen, *An undergraduate laboratory experiment on quantized conductance in nanocontacts*, Am. J. Phys. **67**, 389 (1999).
6. Analog Devices, *OP07 Ultralow Offset Voltage Operational Amplifier*, hoja de datos.

---

Santino Viviani · [LinkedIn](https://www.linkedin.com/in/santino-viviani-33233a379/)

Código bajo licencia MIT; textos, figuras y datos bajo CC BY 4.0.
