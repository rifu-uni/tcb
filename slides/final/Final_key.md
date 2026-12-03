# Guía de Defensa y Conceptos Clave — Presentación Final (`Final_MgFe2O4.pptx`)

Guía lámina por lámina, mapa de procedencia de datos y respuestas rápidas para defender las 13 diapositivas de la presentación final ([`Final_MgFe2O4.pptx`](file:///Users/rifusaki/localRepos/uni/tcb/slides/final/Final_MgFe2O4.pptx)).

> **Nota sobre las Láminas 02–04 (bloque de repaso):** Las derivaciones detalladas de Rietveld, grupos espaciales ($R\bar{3}c$ / $Fd\bar{3}m$), parámetros de Caglioti ($U,V,W$), Scherrer vs. Williamson–Hall, segmentación SEM, balance de masa de Mg en EDS y Kubelka–Munk/Tauc ($n=2$ vs. $n=1/2$) están explicadas en detalle en [`slides/avances/Avances_key.md`](file:///Users/rifusaki/localRepos/uni/tcb/slides/avances/Avances_key.md). Aquí tienes un resumen ejecutivo para las Láminas 02–04 y la guía completa para todo el material **nuevo** (**Láminas 05–13**).

---

## 1. Repaso rápido — Láminas 02–04 (Síntesis, DRX, SEM-EDS, UV-Vis-NIR)

| Lámina | Cifras clave en pantalla | Qué decir si preguntan |
| :--- | :--- | :--- |
| **02 · Síntesis** | $4.06\text{ g}\ \text{Fe(NO}_3)_3\cdot 9\text{H}_2\text{O}$ + $1.31\text{ g}\ \text{Mg(NO}_3)_2\cdot 6\text{H}_2\text{O}$ ($\text{Mg:Fe} = 1:1.97$); $\text{NH}_4\text{OH}$ a $\text{pH } 10\text{--}11$; calcinación $400\,^\circ\text{C}$ y $600\,^\circ\text{C}$ ($2\text{ h}$ c/u) | La coprecipitación mezcla los cationes a escala molecular y permite cristalizar entre $400$ y $600\,^\circ\text{C}$ (vs. $\ge 1100\,^\circ\text{C}$ en estado sólido). Parte del $\text{Mg}^{2+}$ se perdió en el sobrenadante durante los lavados acuosos, por lo que la hematita terminó siendo mayoritaria. |
| **03 · DRX y SEM-EDS** | HighScore Rietveld: **$96.3\text{ / }3.7\text{ \%}$** ($400\,^\circ\text{C}$) $\to$ **$95.3\text{ / }4.7\text{ \%}$** ($600\,^\circ\text{C}$), $R_{wp}=1.46\text{--}1.54\%$; $a_{\text{espinela}}: 8.350 \to 8.381\text{ \AA}$ ($+0.37\%$); Scherrer $D: 18.2 \to 28.7\text{ nm}$; SEM $d_{50} = 161\text{ nm}$; EDS $\text{Fe:Mg} = 69.2:1$ ($\text{Mg} = 0.90\text{ wt\%}$) | El pico aislado $(220)$ en $30.12^\circ$, $(511)$ en $57.03^\circ$ y el hombro $(311)$ en $35.48^\circ$ prueban que la espinela está presente. Los granos SEM ($\sim 161\text{ nm}$) son $6\text{--}9\times$ más grandes que los cristalitos DRX ($18\text{--}29\text{ nm}$) $\Rightarrow$ aglomerados policristalinos. |
| **04 · UV-Vis-NIR** | Espinela $E_{g,1} \approx 1.70\text{ eV}$; Hematita $E_{g,2} = 2.01\text{--}2.06\text{ eV}$; Régimen A ($1.10\text{--}1.45\text{ eV}$) = transición $d\text{--}d$ de $\text{Fe}^{3+}$; $695\text{--}800\text{ nm}$ = cambio de detector PMT/InGaAs | Dos bordes lineales en el visible confirman dos fases semiconductoras y motivan directamente probar fotocatálisis bajo luz visible con azul de metileno. |

---

## 2. Espectroscopía Raman — Láminas 05–07 (Spectragryph, RRUFF y Fityk)

### Lámina 05: Línea base en Spectragryph, RRUFF y exclusión de maghemita `R140712`

#### A. ¿Por qué medimos a `785 nm` con filtro de densidad neutra al `0.1%`?
- Los óxidos de hierro absorben con fuerza la luz láser. Como demostraron **de Faria, Venâncio Silva y de Oliveira (1997)** (*J. Raman Spectrosc.* 28, 873–878), usar potencia láser alta calienta localmente el polvo bajo el objetivo del microscopio y **convierte térmicamente la maghemita ($\gamma\text{-Fe}_2\text{O}_3$) o magnetita ($\text{Fe}_3\text{O}_4$) en hematita ($\alpha\text{-Fe}_2\text{O}_3$)** *durante la medición*.
- Atenuar el láser al **$0.1\%$** (y compensar acumulando $20\text{ s} \times 6 = 120\text{ s}$) evita el calentamiento local y garantiza que estemos viendo las fases reales a temperatura ambiente.

#### B. ¿Por qué excluimos la maghemita RRUFF `R140712` y usamos bandas sombreadas?
- En RRUFF, el único registro de maghemita es `R140712`:
  - A **$780\text{ nm}$ / $600\text{ mW}$**, esa potencia tan alta transformó parcialmente el espécimen de RRUFF en **hematita desplazada por temperatura** (`~217, ~283, ~395, ~590 cm⁻¹`), razón por la cual la búsqueda automática dio un falso `77.2%` de coincidencia.
  - A **$532\text{ nm}$ / $150\text{ mW}$**, la propia base de RRUFF lo clasifica apenas como calidad `fair` (ruidoso y con bandas anchas espurias en `~850` y `~1040 cm⁻¹`).
- Por eso, en lugar de graficar una referencia defectuosa, [`raman_spectragryph.pdf`](file:///Users/rifusaki/localRepos/uni/tcb/article/figs/raman_spectragryph.pdf) sombrea las **zonas donde la maghemita tiene bandas características** según de Faria et al. (1997) (**$340\text{--}370$**, **$695\text{--}730$** y **$1390\text{--}1440\text{ cm}^{-1}$**), donde nuestra muestra permanece completamente plana.

#### C. ¿Por qué nuestra muestra no se parece visualmente a `Magnesioferrita R060869` (`11.3%`)?
Si el profesor señala la curva superior (`Magnesioferrita R060869`) y pregunta *"¿Por qué tu espectro no se parece a esa referencia?"*, tienes **dos respuestas sólidas**:
1. **Fracción de fase y sección eficaz Raman:** Nuestro polvo tiene **95–96 % en peso de hematita** y apenas **4–5 % de espinela** (DRX), y además la hematita dispersa Raman mucho más fuerte que las ferritas cúbicas. Una búsqueda 1-a-1 frente a una espinela pura *tiene* que dar puntaje bajo (`11.3%`) cuando domina la hematita (`91.5%` con `R060190`).
2. **Cristal natural volcánico vs. polvo sintético:** `R060869` es un cristal natural volcánico (con pico principal en `611 cm⁻¹` por sustituciones catiónicas y efectos de polarización cristalina a `785 nm`). En cambio, la **$\text{MgFe}_2\text{O}_4$ sintetizada en laboratorio** presenta sus 5 modos $Fd\bar{3}m$ ($A_{1g} + E_g + 3T_{2g}$) esperados alrededor de **`215, 330, 485, 550`** y **`~660 cm⁻¹` ($A_{1g}$, el más intenso)**. Por eso añadimos las **líneas ocres discontinuas** y resaltamos la banda **`648–672 cm⁻¹`** ($A_{1g}$), justo sobre nuestro hombro en **`657.4 cm⁻¹`** donde la hematita `R060190` es totalmente plana.

---

### Lámina 06: Deconvolución Voigt en Fityk 1.3.1

#### A. ¿Qué es un perfil Voigt y qué calculó Fityk?
- Un pico Raman real está ensanchado por dos efectos simultáneos:
  1. **Perfil lorentziano** (colas anchas): tiempo de vida finito de los fonones (vibraciones de red).
  2. **Perfil gaussiano** (campana): resolución de la rendija instrumental y desorden inhomogéneo.
- Un perfil **Voigt** es la convolución de ambos. Fityk 1.3.1 ajustó el espectro con línea base corregida de Spectragryph como una **suma de picos individuales** por mínimos cuadrados no lineales (Levenberg–Marquardt):
  $$F(\tilde{\nu}) = \sum_{k=1}^{8} \text{Voigt}_k(\tilde{\nu}) + \text{Lorentziana}_{\text{pedestal}}(\tilde{\nu})$$
- Bondad de ajuste (verificada directamente contra [`analysis/raman/fityk/export.dat`](file:///Users/rifusaki/localRepos/uni/tcb/analysis/raman/fityk/export.dat)):
  - Todo el intervalo ($43.6\text{--}2520.3\text{ cm}^{-1}$, 1005 puntos): **$R^2 = 0.9970$**
  - Región de primer orden ($120\text{--}750\text{ cm}^{-1}$, 256 puntos): **$R^2 = 0.9976$**

#### B. ¿Por qué el pico rojo en `222.7 cm⁻¹` queda por debajo de la curva negra total?
*(Pregunta clave por si alguien hace zoom en el panel (a) de la Lámina 06)*
- La **curva negra sólida** es la **suma vertical** de todos los componentes en cada número de onda.
- Justo debajo del pico Voigt rojo agudo en `222.7 cm⁻¹` ($A_{1g}(1)$, altura `0.443`) se encuentra el **pedestal lorentziano gris discontinuo** (`%_9`, centrado en `222.1 cm⁻¹`, altura `0.134`, $\text{FWHM} = 58.7\text{ cm}^{-1}$):
  $$0.443\ (\text{Voigt rojo}) + 0.134\ (\text{pedestal gris}) + \sim 0.012\ (\text{colas vecinas}) \approx \mathbf{0.589} = \text{máximo experimental}$$
- **¿Por qué apareció ese pedestal gris?** En Fityk se añadió una lorentziana libre cerca de `~240 cm⁻¹` para capturar el hombro débil $E_g(1)$ de la hematita (`~244–245 cm⁻¹`). Al optimizar, Fityk la ensanchó y centró bajo `222 cm⁻¹` para absorber *al mismo tiempo* el ala de baja frecuencia del filtro de `785 nm` (`180–205 cm⁻¹`) y el hombro débil `~244 cm⁻¹`. Como el pedestal ya aporta `0.134`, Fityk ajustó la altura del Voigt rojo a `0.443` para que la suma reproduzca exactamente los datos (`R² = 0.9976`).

#### C. ¿Por qué las cinco bandas de hematita quedan entre `1.7 y 3.2 cm⁻¹` por debajo de R060190?
- Centros en Fityk vs. RRUFF `R060190` (`785 nm`): `222.72` vs. `225.56` (`-2.84`), `290.42` vs. `292.08` (`-1.66`), `407.47` vs. `409.97` (`-2.50`), `492.80` vs. `496.02` (`-3.22`), `608.18` vs. `610.01` (`-1.83 cm⁻¹`).
- Este leve corrimiento hacia el rojo ($\sim 2\text{--}3\text{ cm}^{-1}$) es **coherente con** el confinamiento fonónico y la microdeformación en cristalitos de `~29 nm` (DRX). Lo expresamos con cautela (*"coherente con"*), porque una diferencia de calibración de $\sim 1\text{--}2\text{ cm}^{-1}$ entre dos espectrómetros distintos también puede contribuir.

---

### Lámina 07: Tabla de bandas y diagnóstico honesto $\text{MgFe}_2\text{O}_4$ vs. maghemita

| Banda | Spectragryph ($\text{cm}^{-1}$) | Fityk ($\text{cm}^{-1}$) | FWHM Fityk ($\text{cm}^{-1}$) | RRUFF `R060190` ($\text{cm}^{-1}$) | Asignación |
| :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | `158.43` | `159.27` | `35.2` | — | Borde del filtro de `785 nm` |
| 2 | `223.48` | `222.72` | `10.8` | `225.56` | Hematita $A_{1g}(1)$ |
| 3 | `290.61` | `290.42` | `16.1` | `292.08` | Hematita $E_g(2)+E_g(3)$ |
| 4 | `407.58` | `407.47` | `15.5` | `409.97` | Hematita $E_g(4)$ |
| 5 | `491.78` | `492.80` | `20.7` | `496.02` | Hematita $A_{1g}(2)$ |
| 6 | `608.75` | `608.18` | `18.5` | `610.01` | Hematita $E_g(5)$ |
| 7 | `657.36` | `658.28` | `40.4` | — | $E_u(\text{LO})$ por desorden + posible espinela $A_{1g}$ |
| 8 | `1322.00` | `1312.44` | `71.9` | — | Hematita $2E_u(\text{LO})$ / dos magnones |

#### Cómo rematar la explicación oral
- **Lo que descarta el Raman:** Sin maghemita ($\gamma\text{-Fe}_2\text{O}_3$: cero señal en `~350`, `~710–720` ni `~1400 cm⁻¹`) y sin magnetita ($\text{Fe}_3\text{O}_4$: sin pico agudo dominante en `668–670 cm⁻¹`).
- **Lo que el Raman no resuelve por sí solo:** La hematita tiene 7 modos activos ($2A_{1g}+5E_g$); aquí se resuelven 5 ($E_g(2)+E_g(3)$ se funden en `290.4` y $E_g(1)$ queda en el pedestal). Como la hematita representa el `95–96 %` y su modo por desorden $E_u(\text{LO})$ cae justo en `~658 cm⁻¹` (confirmado por el sobretono `1312.4 cm⁻¹`), **el Raman solo no aísla la señal de $\text{MgFe}_2\text{O}_4$**.
- **Cómo cerramos la identidad de la espinela:** **DRX** (la espinela persiste y expande su celda a $a = 8.381\text{ \AA}$ a **$600\,^\circ\text{C}$**, por encima de la transición $\gamma\text{-Fe}_2\text{O}_3 \to \alpha\text{-Fe}_2\text{O}_3$ de $\sim 400\text{--}500\,^\circ\text{C}$) + **EDS** ($\text{Mg}$ presente) + **Raman** (sin $\gamma\text{-Fe}_2\text{O}_3$) $\Longrightarrow$ **$\text{MgFe}_2\text{O}_4$**.

---

## 3. Fotocatálisis de azul de metileno — Láminas 08–10

### Lámina 08: Diseño del ensayo y pipeline colorimétrico (`sRGB → A_R`)

#### A. ¿Por qué fotografiar los vasos junto a papel blanco en lugar de usar cubetas UV-Vis?
- Sin monitoreo continuo en espectrofotómetro UV-Vis líquido durante 96 h, la colorimetría digital calibrada mide la decoloración de forma reproducible:
  1. **Calibración con ROI de papel blanco local:** Cada foto incluye un papel blanco adyacente. Dividir la intensidad lineal del vaso $I$ entre la intensidad del papel blanco $I_0$ cancela cambios de luz ambiente, sombras y exposición automática de la cámara.
  2. **Linealización sRGB:** Las cámaras guardan JPG con corrección gamma no lineal ($\gamma \approx 2.2$). Antes de aplicar Beer–Lambert, `methylene_colorimetry.ipynb` invierte el perfil sRGB para recuperar intensidad física lineal.
  3. **Absorbancia efectiva en canal rojo ($A_R$):**
     $$A_R = -\log_{10}\!\left(\frac{I_{R,\text{muestra}}}{I_{R,\text{blanco}}}\right)$$
     **¿Por qué el canal rojo?** El azul de metileno se ve azul porque absorbe fuertemente **luz roja** ($\lambda_{\max} \approx 664\text{ nm}$). Al degradarse el colorante, deja de absorber rojo: $I_R$ sube y $A_R$ baja de forma proporcional a la concentración.
  4. **Contraste perceptual CIELAB $\Delta E_{2000}$:** Mide diferencia total de color para el ojo humano (un cambio $\Delta E \approx 1\text{--}2$ ya es perceptible; $\Delta E_{2000} = 31.8$ al Día 4 es una decoloración evidente a simple vista).

#### B. ¿Cómo funciona la corrección por evaporación?
- Durante 4 días al aire libre, el volumen bajó de **$100\text{ mL} \to 80\text{--}82\text{ mL}$** ($\sim 18\text{--}20\%$ de evaporación).
- La evaporación **concentra** el tinte remanente (haciendo que $A_R$ parezca *mayor* que a volumen constante, lo que *subestima* ligeramente la degradación real).
- Multiplicar la absorbancia por $V(t)/V_0$ convierte concentración ($C$) en cantidad total de colorante remanente ($n \propto C \cdot V$):
  $$D_{\text{corr}}(t) = 1 - \frac{A_R(t)\,V(t)}{A_R(0)\,V_0}$$
- Por eso, corregir por volumen sube levemente la degradación del Día 4 de **$53.3\%$ (aparente)** a **$53.8\%$ (corregida)**, descartando que la evaporación explique el cambio.

---

### Lámina 09: Resultados cuantitativos (24 h vs. 96 h)

| Condición | Absorbancia roja $A_R$ | Degradación en rojo (aparente / corr.) | Canal verde / $\Delta E_{2000}$ | Lectura |
| :--- | :---: | :---: | :---: | :--- |
| **Controles C1 / C2** (sin catalizador) | $3.22 \pm 0.18 \to 3.08 \pm 0.02$ | Estables en 96 h | Cambio mínimo | **Descarta fotólisis espontánea** por luz ambiente/solar |
| **Catalizador H1 / H2 — Día 1** (~24 h, $n=6$) | $2.97 \pm 0.26$ | $7.8\%$ ($3.0 \pm 5.5\%$ corr.; $7.5\text{--}12.1\%$ difusa) | $\Delta E_{2000} = 11.9$ | Inicio lento |
| **Catalizador H1 / H2 — Día 4** (~96 h, $n=2$ difusa) | $1.44 \pm 0.12$ | **$53.3 \pm 3.6\%$** (**$53.8 \pm 3.6\%$** corr.) | **$79.8 \pm 0.5\%$** verde ($80.0\%$ corr.); **$\Delta E_{2000} = 31.8 \pm 5.0$** | Decoloración catalítica clara frente a controles |

- **¿Por qué el canal verde (`79.8%`) marca más que el rojo (`53.3%`)?**  
  A concentración inicial alta, el canal rojo arranca cerca de saturación óptica ($A_R \approx 3.2$, menos del $0.1\%$ de luz roja transmitida), lo que comprime la sensibilidad inicial; el canal verde ($\sim 530\text{--}570\text{ nm}$, en el flanco de la banda del azul de metileno) se mantiene en zona lineal no saturada. Reportar **rojo (`~53%`) como cifra principal conservadora** y **verde (`~80%`) + $\Delta E_{2000}$ (`31.8`) como soporte** es metodológicamente serio.

---

### Lámina 10: Mecanismo propuesto y límites cinéticos

1. **Vía fotoelectroquímica propuesta (marco bibliográfico):**
   - La luz visible ($h\nu \ge E_g \approx 1.70\text{--}2.06\text{ eV}$) excita pares $e^-_{\text{CB}} / h^+_{\text{VB}}$.
   - Los huecos ($h^+$) oxidan agua/$\text{OH}^-$ generando radicales hidroxilo ($\cdot\text{OH}$) o directamente el colorante; los electrones ($e^-$) reducen $\text{O}_2$ disuelto a superóxido ($\cdot\text{O}_2^-$).
2. **Limitación experimental que conviene decir de frente:**
   - C1/C2 descartan fotólisis sin catalizador, **pero** no hicimos control en **oscuridad** (para medir adsorción pura sobre el polvo) ni pruebas con **atrapadores de radicales** (p. ej. isopropanol/EDTA). Por eso la lámina presenta la ruta como **hipótesis** y aclara que esas pruebas siguen pendientes.
3. **¿Por qué tarda 96 horas (escala de días) en vez de horas?**
   1. **Fracción minoritaria de espinela:** Solo $3.7\text{--}4.7\%$ de $\text{MgFe}_2\text{O}_4$ (la hematita pura sufre recombinación rápida $e^-/h^+$).
   2. **Baja relación área/volumen:** Los cúmulos SEM de $\sim 161\text{ nm}$ exponen menos superficie activa que nanopartículas dispersas.
   3. **Sin oxidantes externos:** Luz ambiental/solar suave sin adición de $\text{H}_2\text{O}_2$.

---

## 4. Propiedades del material y potencial de heterounión — Láminas 11–12

> **Regla de oro en Láminas 11–12:** Separa siempre **lo reportado en literatura para fases puras** de **lo medido en nuestra muestra**. Medimos estructura (DRX), morfología/composición (SEM-EDS), brechas ópticas (UV-Vis), Raman y decoloración de MB. **No** medimos magnetización ($M_s$, VSM) ni propiedades dieléctricas ($\varepsilon_r$, $\tan\delta$).

### Lámina 11: Conceptos físicos clave *(apóyate en el diagrama inferior)*
- *En pantalla (panel inferior):* línea de regímenes magnéticos frente a $T_{\text{amb}} \approx 298\text{ K}$ y esquema de espines ($A$ vs. $B$ e inclinación basal).

#### Magnesioferrita ($\text{MgFe}_2\text{O}_4$, espinela cúbica $Fd\bar{3}m$)
- **Espinela parcialmente inversa ($\delta \approx 0.78\text{--}0.95$):** Fórmula $(\text{Mg}_{1-\delta}\text{Fe}_\delta)_A[\text{Mg}_\delta\text{Fe}_{2-\delta}]_B\text{O}_4$. En una espinela normal ($\delta = 0$), $\text{Mg}^{2+}$ ocupa los sitios tetraédricos ($A$); al invertirse ($\delta \to 1$), $\text{Mg}^{2+}$ pasa a los sitios octaédricos ($B$) y $\text{Fe}^{3+}$ se reparte entre $A$ y $B$. Como los espines de $A$ y $B$ se acoplan antiparalelos pero $\text{Mg}^{2+}$ no es magnético ($0\,\mu_B$), queda un momento neto $\Rightarrow$ **ferrimagnetismo blando** ($M_s = 43.35\text{ emu/g}$ en $\text{MgFe}_2\text{O}_4$ pura, recuperable con imán; temperatura crítica $T_c \approx 710\text{ K}$).
- **Transporte por *hopping* y bajas pérdidas ($\varepsilon_r \approx 9$, $\tan\delta \approx 0.1$ a $\sim 7\text{ MHz}$):** Es un óxido de alta resistividad donde la conducción ocurre por saltos térmicos (*polaron hopping*) entre iones $\text{Fe}^{2+} \leftrightarrow \text{Fe}^{3+}$ en sitios $B$. Al tener alta resistividad, minimiza corrientes parásitas en alta frecuencia.

#### Hematita ($\alpha\text{-Fe}_2\text{O}_3$, corindón $R\bar{3}c$)
- **Polimorfo estable:** Fase más estable del $\text{Fe}_2\text{O}_3$ (por eso la maghemita se convierte en hematita al calentar).
- **Temperatura de Morin ($T_M = 265\text{ K}$, $-8\,^\circ\text{C}$):** Por debajo de $265\text{ K}$, los espines $\text{Fe}^{3+}$ se alinean exactamente antiparalelos al eje $c$ $\Rightarrow$ **antiferromagnética pura** (momento neto nulo).
- **Inclinación de espines (*canting*) / Ferromagnetismo débil ($265\text{ K} < T < 961\text{ K}$):** A temperatura ambiente, los espines giran al plano basal y se inclinan un ángulo diminuto (*spin canting*), generando un momento magnético neto muy débil.
- **Temperatura de Néel ($T_N = 961\text{ K}$):** Por encima de $961\text{ K}$, la agitación térmica rompe el orden magnético y pasa a **paramagnética**.

### Lámina 12: ¿Por qué acoplar $\alpha\text{-Fe}_2\text{O}_3$ con $\text{MgFe}_2\text{O}_4$? *(esquema de bandas a la derecha)*
- *En pantalla (derecha):* separación esquemática $e^-/h^+$ hacia bandas opuestas (Hou et al., 2013) junto con los $E_g$ medidos aquí ($1.70$ y $2.01\text{--}2.06\text{ eV}$), aclarando que es una referencia cualitativa sin potenciales electroquímicos medidos en la muestra.
- **Heterounión semiconductora:** Cuando dos semiconductores con bordes de banda escalonados ($\alpha\text{-Fe}_2\text{O}_3$ y $\text{MgFe}_2\text{O}_4$) comparten interfase, electrones y huecos fotogenerados migran hacia fases opuestas, reduciendo la recombinación y aumentando la estabilidad frente a fotocorrosión (Hou et al., 2013).
- **Alcance honesto:** Nuestro polvo ya coexiste con ambos bordes ópticos ($1.70$ y $2.01\text{--}2.06\text{ eV}$) y muestra decoloración visible, **pero** con solo $4\text{--}5\%$ de espinela todavía no podemos demostrar separación interfacial ni recuperación magnética sin optimizar la síntesis (Lámina 13).

### Lámina 13: Conclusiones integrales y hoja de ruta
- **Próximos pasos experimentales en pantalla:**
  1. **Maximizar fracción de espinela:** controlar pH y calcinación para obtener $\text{MgFe}_2\text{O}_4$ mayoritaria.
  2. **Controles fotocatalíticos y UV-Vis:** seguir el pico de $664\text{ nm}$ por espectrofotometría añadiendo control en oscuridad, atrapadores de radicales y ciclos de reuso.
  3. **Magnetometría VSM y recuperación:** medir curvas $M(H)$ y evaluar la separación magnética externa en suspensión acuosa antes y después de enriquecer la espinela.

---

## 5. Respuestas rápidas para preguntas difíciles del jurado

1. **P: "¿Por qué no obtuvieron $\text{MgFe}_2\text{O}_4$ pura?"**  
   *R:* A $\text{pH } 10\text{--}11$ con $\text{NH}_4\text{OH}$, el $\text{Fe(OH)}_3$ precipita por completo ($K_{\text{ps}} \approx 10^{-38}$), mientras que el $\text{Mg(OH)}_2$ es mucho más soluble ($K_{\text{ps}} \approx 5.6 \times 10^{-12}$) y forma complejos solubles con amonio. Gran parte del $\text{Mg}^{2+}$ se perdió en el sobrenadante durante los lavados, dejando exceso de hierro que cristalizó como $95\text{--}96\%$ $\alpha\text{-Fe}_2\text{O}_3$.

2. **P: "¿El Raman demostró por sí solo que la espinela es $\text{MgFe}_2\text{O}_4$?"**  
   *R:* No por sí solo. El Raman confirma que domina la hematita (`91.5%` con `R060190`) y descarta maghemita (`~350, ~710–720, ~1400 cm⁻¹` ausentes) y magnetita (`668–670 cm⁻¹` agudo ausente). El hombro en `657.4 cm⁻¹` coincide con el modo $A_{1g}$ esperado de $\text{MgFe}_2\text{O}_4$ sintética (`~660 cm⁻¹`), pero se solapa con $E_u(\text{LO})$ de hematita desordenada. La identidad se cierra combinando **DRX** (la espinela resiste y expande a $8.381\text{ \AA}$ a $600\,^\circ\text{C}$, sobre la conversión $\gamma \to \alpha$) + **EDS** ($\text{Mg}$ presente) + **Raman** (sin maghemita).

3. **P: "¿Por qué no graficaron el espectro de maghemita de RRUFF?"**  
   *R:* El único registro de RRUFF (`R140712`) a $780\text{ nm}$ se midió a $600\text{ mW}$, potencia que lo transformó térmicamente en hematita desplazada—justo el artefacto de de Faria et al. (1997) que evitamos con nuestro filtro de `0.1%`—y su espectro a $532\text{ nm}$ ($150\text{ mW}$) es de calidad `fair` con bandas anchas de fondo. Sombrear las zonas reportadas en literatura es más riguroso y limpio.

4. **P: "¿Por qué el pico rojo en `222.7 cm⁻¹` no llega hasta la curva negra en la Lámina 06?"**  
   *R:* Porque la curva negra es la suma de todos los componentes. Debajo del pico Voigt rojo (`0.443`), Fityk colocó un pedestal lorentziano ancho gris (`0.134`, $\text{FWHM} = 58.7\text{ cm}^{-1}$) que absorbe a la vez el ala de baja frecuencia del filtro y el hombro débil $E_g(1)$ (`~244 cm⁻¹`). La suma (`0.443 + 0.134 + colas ≈ 0.589`) ajusta el máximo experimental con $R^2 = 0.9976$.

5. **P: "¿Cómo saben que el cambio del azul de metileno no fue solo evaporación o luz solar?"**  
   *R:* Los controles C1 y C2 sin catalizador permanecieron estables durante las 96 h ($A_R = 3.22 \to 3.08$), descartando fotólisis espontánea. Y la evaporación ($100 \to 80\text{--}82\text{ mL}$) concentra el tinte en lugar de diluirlo; al corregir por balance de masa, la degradación en rojo incluso sube ligeramente de `53.3%` a `53.8%`.

6. **P: "¿Podría ser adsorción en la superficie en vez de fotocatálisis?"**  
   *R:* Parte de la remoción puede ser adsorción: como aún no realizamos un control en oscuridad ni ensayos con atrapadores de radicales, en la Lámina 10 presentamos el mecanismo como hipótesis y planteamos esos controles como paso inmediato para separar adsorción de degradación fotocatalítica.

7. **P: "¿Ustedes midieron los `43.35 emu/g` o la tangente de pérdidas dieléctricas?"**  
   *R:* No, esos son valores bibliográficos de referencia para $\text{MgFe}_2\text{O}_4$ pura (como se indica explícitamente en la Lámina 11). Al tener `95–96%` de hematita débilmente ferromagnética, nuestra muestra actual tendrá una magnetización mucho menor hasta aumentar la fracción de espinela.
