# Gestión y Control — Contraloría IA
## Plataforma de Supervisión Regulatoria Inteligente para Casas de Bolsa

> **Documento ejecutivo para presentación a Dirección**
> Elaborado por: Contraloría Interna · Versión Demo CNBV · Abril 2026

---

## El problema que resolvemos

La Contraloría de una Casa de Bolsa enfrenta hoy una paradoja operativa: la normativa es cada vez más exigente, el volumen de operaciones crece, y los equipos de supervisión siguen siendo los mismos. El resultado es predecible — revisiones manuales, muestras insuficientes, hallazgos tardíos y sanciones que pudieron evitarse.

La **Circular Única de Casas de Bolsa (CUCB)** impone obligaciones concretas: verificar idoneidad, documentar expedientes, monitorear concentración, validar conocimiento del cliente. Cada operación, cada instrumento, cada asesor deben ser evaluados. Hacerlo con procesos manuales no es eficiente ni suficiente.

**Gestión y Control** es la respuesta: una plataforma de inteligencia artificial diseñada exclusivamente para el entorno regulatorio de las Casas de Bolsa en México, que automatiza la vigilancia continua y convierte la Contraloría en una función proactiva.

---

## Fundamento regulatorio

El sistema fue construido artículo por artículo sobre la CUCB 2024. Cada verificación tiene nombre, número y consecuencia legal.

| Artículo CUCB | Obligación regulatoria | Módulo que la cubre |
|---|---|---|
| **Art. 87** | Revelación de riesgos al cliente antes de la operación | Prácticas de Venta |
| **Art. 130** | Registro e identificación del cliente (KYC) | Prácticas de Venta |
| **Art. 176** | Idoneidad del instrumento respecto al perfil de riesgo | Prácticas de Venta · Expediente de Asesor |
| **Art. 195** | Revelación de costos y comisiones firmada | Prácticas de Venta |
| **Art. 196** | Trazabilidad de instrucciones de inversión | Expediente de Asesor |
| **Art. 210** | Prueba de conocimiento para productos complejos (nivel ≥ 6) | Prácticas de Venta |
| **Art. 217** | Obligación de reportar a CNBV conductas irregulares | Expediente de Asesor |
| **Art. 226** | Límite de concentración (20% máximo por instrumento) | Prácticas de Venta · Alertas |

Ninguna verificación es genérica. Cada una reproduce la lógica exacta del artículo y emite un **Dictamen de Auditoría** con texto de soporte legal, consecuencia jurídica y medida correctiva recomendada.

---

## Arquitectura funcional

La plataforma está compuesta por cinco módulos operativos y tres agentes de inteligencia artificial que trabajan en tiempo real.

### 1. Dashboard Ejecutivo
Panel de control central con indicadores en tiempo real: operaciones procesadas, tasa de cumplimiento CUCB, alertas activas por severidad y estado del sistema. Diseñado para la lectura de un Director en 30 segundos.

### 2. Auditoría de Estrategia
Motor de evaluación de estrategias de inversión. Analiza si el instrumento, el precio de entrada, el stop loss, el take profit y la asignación porcentual son coherentes con el perfil objetivo del cliente y con los límites normativos. Emite una calificación de riesgo operacional por estrategia.

### 3. Prácticas de Venta — `SalesValidatorAgent`
El módulo más crítico para cumplimiento CUCB. Procesa instrucciones de inversión en lote y ejecuta automáticamente ocho verificaciones sobre cada operación:

- ¿El cliente existe y tiene expediente activo? (Art. 130)
- ¿El instrumento es idóneo para su perfil de riesgo? (Art. 176)
- ¿Firmó revelación de riesgos? (Art. 87)
- ¿Firmó revelación de costos? (Art. 195)
- ¿Tiene prueba de conocimiento para productos nivel ≥ 6? (Art. 210)
- ¿La operación supera el límite de concentración del 20%? (Art. 226)

**Funcionalidad estrella — Test de Idoneidad (Art. 176):** El sistema cruza automáticamente el perfil de riesgo declarado de cada cliente contra su posición real de cartera por instrumento. Identifica brechas (por ejemplo: cliente conservador con 15% en ACCIONES), calcula el porcentaje de cartera afectado y emite una observación regulatoria con recomendación de adecuación. Esto es exactamente lo que CNBV revisa en una visita de inspección.

### 4. Alertas Tempranas — `AlertDetectorAgent`
Sistema de detección de señales anómalas antes de que se conviertan en infracciones. Monitorea patrones de concentración, operaciones fuera de horario, instrucciones sin trazabilidad y acumulación de hallazgos por asesor. Las alertas se clasifican por severidad: **Baja · Media · Alta · Crítica**.

### 5. Expediente de Auditoría Continua del Asesor
El módulo más innovador de la plataforma. Cada asesor tiene un expediente digital de seguimiento permanente que integra:

**Scoring de riesgo regulatorio (0–100):** Cinco categorías ponderadas según impacto normativo:

| Categoría | Peso | Qué mide |
|---|---|---|
| Idoneidad y Perfil | 25% | Coincidencia instrumento–perfil cliente |
| Documentación Regulatoria | 20% | Completitud y vigencia de expedientes |
| Concentración de Cartera | 20% | Cumplimiento del límite Art. 226 |
| Riesgo Operacional | 20% | Trazabilidad e integridad de instrucciones |
| Conducta y Ética | 15% | Quejas, incidencias y comportamiento ético |

**Análisis de idoneidad por asesor (Art. 176):** KPI que mide qué porcentaje de los clientes de un asesor mantienen posiciones acordes a su perfil. Un asesor con 47% de idoneidad — como se muestra en el demo — es una señal de alerta mayor que amerita supervisión inmediata.

**Dictamen final con cuatro posibles resoluciones:** APROBADO · OBSERVADO · SANCIONADO · SUSPENDIDO. Cada dictamen incluye evaluación de estrategia, observaciones, recomendaciones numeradas y sanciones propuestas con base legal.

---

## Tres agentes de inteligencia artificial

El sistema no es un formulario de verificación. Detrás de cada módulo hay un agente que razona sobre los datos.

**`SalesValidatorAgent`** — Valida lotes de instrucciones aplicando las reglas CUCB con un nivel de confianza por operación (0–100%). Detecta patrones que individualmente parecen menores pero en conjunto señalan riesgo sistémico.

**`AlertDetectorAgent`** — Monitorea el flujo de operaciones y genera alertas preventivas. Opera de forma continua y escala la severidad cuando un patrón se repite o cuando la acumulación supera umbrales predefinidos.

**`StrategyAuditorAgent`** — Evalúa la coherencia técnica y regulatoria de las estrategias de inversión propuestas, antes de que se ejecuten.

---

## Beneficios concretos para la institución

### Cobertura total vs. muestreo
Un proceso manual revisa el 5–10% de las operaciones. **El sistema revisa el 100%**, sin excepción, sin fatiga, sin sesgo.

### Tiempo real vs. revisión periódica
Las infracciones no esperan al cierre mensual. El sistema detecta y alerta en el momento en que la instrucción entra al sistema, cuando aún hay tiempo de corregir.

### Evidencia auditable
Cada dictamen genera un registro con timestamp, artículo aplicado, datos evaluados y resultado. Si CNBV realiza una visita de inspección, la Contraloría puede presentar el historial completo de cada operación revisada.

### Reducción del riesgo sancionatorio
Las multas de CNBV por incumplimiento al Art. 176 o Art. 210 pueden representar desde amonestaciones hasta suspensión temporal de operaciones. Un sistema que detecta estas brechas antes de que ocurran protege a la institución de consecuencias legales y reputacionales.

### Liberación del equipo de Contraloría
Los analistas dejan de hacer revisiones rutinarias y se enfocan en los casos que realmente requieren criterio humano: los que el sistema marca como SANCIONADO u OBSERVADO con alta prioridad.

---

## Escalabilidad — Lo que viene

La versión demo muestra las capacidades sobre un conjunto acotado de datos. La arquitectura fue diseñada para crecer sin rediseño.

### Corto plazo (3–6 meses)

- **Conexión a core bancario:** Reemplazar los datos simulados con el feed real de instrucciones, expedientes y posiciones de cartera del sistema operativo de la Casa de Bolsa
- **Exportación regulatoria:** Generación automática de reportes en el formato requerido por CNBV para visitas de inspección
- **Módulo de cuestionarios:** Digitalización del cuestionario de idoneidad CUCB con validación automática y alertas de vencimiento de perfil

### Mediano plazo (6–12 meses)

- **Ampliación del catálogo de instrumentos:** Incorporar Warrants, ETFs, CKDs, FIBRAs de deuda, y cualquier instrumento nuevo que CNBV regule
- **Motor de reglas configurable:** Permitir que la Contraloría defina sus propios umbrales y parámetros de riesgo sin modificar código
- **Comparativo entre asesores:** Ranking normalizado por cartera, experiencia y mercado para identificar outliers estadísticos con mayor precisión
- **Integración con CONDUSEF:** Cruce automático de quejas registradas por cliente para enriquecer el scoring del asesor

### Largo plazo (12–24 meses)

- **Modelo predictivo de riesgo:** Usar el historial de infracciones y patrones de operación para predecir qué asesores y clientes tienen mayor probabilidad de incumplimiento en los próximos 90 días
- **Expansión multientidad:** Adaptar la plataforma para supervisar simultáneamente múltiples entidades del grupo financiero (SOFOM, SIEFORE, Operadora de Fondos) con un solo dashboard consolidado
- **Reportería automática a regulador:** Envío programado de reportes periódicos a CNBV en el formato electrónico requerido, con firma digital y acuse de recibo

---

## Por qué ahora

La CNBV ha intensificado su programa de visitas de inspección. Las multas y sanciones por incumplimiento al CUCB aumentaron en frecuencia y monto durante 2024–2025. Las instituciones que demuestren procesos de supervisión robustos y documentados tienen menor exposición sancionatoria y mayor capacidad de negociación en caso de hallazgo.

Implementar esta plataforma no es un gasto tecnológico. Es una inversión en blindaje regulatorio.

---

## Resumen ejecutivo en tres líneas

**El sistema audita el 100% de las operaciones en tiempo real, con fundamento artículo por artículo en la CUCB, y convierte cada hallazgo en un dictamen con evidencia auditable.**

Esto es lo que CNBV espera encontrar cuando toca la puerta.

---

*Gestión y Control — Contraloría IA · Demo CNBV / CUCB 2024*
*Uso exclusivamente interno · Documento confidencial*
