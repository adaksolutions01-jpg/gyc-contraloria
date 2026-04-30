from flask import Blueprint, jsonify, render_template

advisor_bp = Blueprint("advisor", __name__)


def _score(cats):
    return round(sum(c["score"] * c["weight"] / 100 for c in cats))


_C1 = [
    {"key": "idoneidad",     "label": "Idoneidad y Perfil",       "score": 12, "weight": 25, "observation": "Sin incidencias. Perfiles asignados acordes al instrumento en el 100% de las operaciones auditadas."},
    {"key": "documentacion", "label": "Documentación Regulatoria", "score":  8, "weight": 20, "observation": "Documentación completa en 41/42 clientes. Un expediente con firma de costos pendiente de renovación."},
    {"key": "concentracion", "label": "Concentración de Cartera",  "score": 18, "weight": 20, "observation": "3 operaciones con concentración entre 18-21%. Riesgo menor, dentro de tolerancia histórica."},
    {"key": "operacional",   "label": "Riesgo Operacional",        "score": 10, "weight": 20, "observation": "Instrucciones bien documentadas. Sin errores de captura ni instrucciones no autorizadas."},
    {"key": "conducta",      "label": "Conducta y Ética",          "score":  5, "weight": 15, "observation": "Sin quejas. Sin sanciones previas. Conducta ejemplar en todo el período auditado."},
]
_C2 = [
    {"key": "idoneidad",     "label": "Idoneidad y Perfil",       "score": 45, "weight": 25, "observation": "4 de 28 operaciones con instrumentos no acordes al perfil. Clientes conservadores con exposición en ACCIONES."},
    {"key": "documentacion", "label": "Documentación Regulatoria", "score": 55, "weight": 20, "observation": "6 expedientes con documentación incompleta. 3 sin prueba de conocimiento para productos de nivel ≥6."},
    {"key": "concentracion", "label": "Concentración de Cartera",  "score": 38, "weight": 20, "observation": "5 operaciones superaron el 20% de concentración. Promedio de exceso: 7.4 puntos porcentuales."},
    {"key": "operacional",   "label": "Riesgo Operacional",        "score": 30, "weight": 20, "observation": "2 instrucciones con datos incompletos. 1 operación ejecutada sin confirmación escrita del cliente."},
    {"key": "conducta",      "label": "Conducta y Ética",          "score": 20, "weight": 15, "observation": "1 queja formal de cliente resuelta. Sin sanciones previas. En proceso de mejora continua."},
]
_C3 = [
    {"key": "idoneidad",     "label": "Idoneidad y Perfil",       "score": 72, "weight": 25, "observation": "8 de 15 clientes con instrumentos no acordes al perfil. Patrón recurrente de DERIVADOS en perfiles moderados."},
    {"key": "documentacion", "label": "Documentación Regulatoria", "score": 80, "weight": 20, "observation": "10 expedientes con documentación crítica faltante. Sin prueba de conocimiento en el 60% de operaciones complejas."},
    {"key": "concentracion", "label": "Concentración de Cartera",  "score": 65, "weight": 20, "observation": "Concentración promedio del 38% en derivados. Máximo registrado: 62% del portafolio en un solo instrumento."},
    {"key": "operacional",   "label": "Riesgo Operacional",        "score": 70, "weight": 20, "observation": "3 instrucciones sin trazabilidad. 2 operaciones fuera del horario autorizado. 1 orden sin folio."},
    {"key": "conducta",      "label": "Conducta y Ética",          "score": 60, "weight": 15, "observation": "3 quejas formales. 1 queja ante CONDUSEF en proceso. Comunicación verbal sin respaldo escrito."},
]
_C4 = [
    {"key": "idoneidad",     "label": "Idoneidad y Perfil",       "score":  8, "weight": 25, "observation": "Excelente manejo de perfiles. 100% de instrumentos acordes. Actualización periódica de cuestionarios."},
    {"key": "documentacion", "label": "Documentación Regulatoria", "score":  5, "weight": 20, "observation": "Documentación completa y actualizada en los 75 expedientes. Renovaciones preventivas antes del vencimiento."},
    {"key": "concentracion", "label": "Concentración de Cartera",  "score": 12, "weight": 20, "observation": "Concentración máxima: 17.2%. Gestión activa de diversificación. Sin incidencias en el período."},
    {"key": "operacional",   "label": "Riesgo Operacional",        "score":  6, "weight": 20, "observation": "Instrucciones completas y trazables en el 100% de operaciones. Uso consistente del registro electrónico."},
    {"key": "conducta",      "label": "Conducta y Ética",          "score":  3, "weight": 15, "observation": "Cero quejas de clientes. Sin sanciones. Reconocimiento interno por buenas prácticas de cumplimiento 2025."},
]

_IDO1 = {
    "total_clients": 42, "n_alineados": 41, "n_desalineados": 1, "pct_alineados": 98,
    "casos_desalineados": [
        {"cliente": "Gabriela Torres Méx", "instrumento": "FIBRA", "nivel": 5, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 18},
    ],
}
_IDO2 = {
    "total_clients": 28, "n_alineados": 20, "n_desalineados": 8, "pct_alineados": 71,
    "casos_desalineados": [
        {"cliente": "Marco Salinas Díaz",  "instrumento": "ACCIONES",  "nivel": 6, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 35},
        {"cliente": "Javier Peña Torres",  "instrumento": "DERIVADOS", "nivel": 7, "max_permitido": 5, "perfil": "moderado",    "pct_posicion": 42},
        {"cliente": "Lucía Fuentes Alba",  "instrumento": "ACCIONES",  "nivel": 6, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 28},
    ],
}
_IDO3 = {
    "total_clients": 15, "n_alineados": 7, "n_desalineados": 8, "pct_alineados": 47,
    "casos_desalineados": [
        {"cliente": "Rosa Espinoza Gil",    "instrumento": "DERIVADOS", "nivel": 7, "max_permitido": 5, "perfil": "moderado",    "pct_posicion": 62},
        {"cliente": "Samuel Ortiz Mora",    "instrumento": "DERIVADOS", "nivel": 7, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 55},
        {"cliente": "Irene Castro Vidal",   "instrumento": "ACCIONES",  "nivel": 6, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 40},
        {"cliente": "Felipe Guerrero Ríos", "instrumento": "FIBRA",     "nivel": 5, "max_permitido": 3, "perfil": "conservador", "pct_posicion": 30},
    ],
}
_IDO4 = {
    "total_clients": 75, "n_alineados": 74, "n_desalineados": 1, "pct_alineados": 99,
    "casos_desalineados": [
        {"cliente": "Jorge Navarro Alva", "instrumento": "DERIVADOS", "nivel": 7, "max_permitido": 6, "perfil": "agresivo", "pct_posicion": 15},
    ],
}

EXPEDIENTES = {
    "ADV-001": {
        "advisor_id": "ADV-001", "name": "Carlos Mendoza Reyes",
        "license": "AMIB-45823", "category": "A", "years_experience": 8,
        "total_clients": 42, "portfolio_value_mxn": 85_000_000,
        "period": "Ene 2024 – Abr 2026", "risk_categories": _C1, "client_idoneidad": _IDO1,
        "operations": [
            {"folio": "OP-2024-0312", "fecha": "12 Mar 2024", "cliente": "Ana Martínez López",   "instrumento": "CETES",    "monto": 25_000,  "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-0445", "fecha": "28 Mar 2024", "cliente": "Roberto Silva Cruz",   "instrumento": "BONOS",    "monto": 150_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-0601", "fecha": "15 Abr 2024", "cliente": "Gabriela Torres Méx", "instrumento": "FIBRA",    "monto": 200_000, "resultado": "ADVERTENCIA", "n_inf": 1},
            {"folio": "OP-2024-0788", "fecha": "02 May 2024", "cliente": "Luis Herrera Soto",   "instrumento": "ACCIONES", "monto": 500_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1023", "fecha": "20 Jun 2024", "cliente": "Carmen Vega Luna",    "instrumento": "CETES",    "monto": 80_000,  "resultado": "CUMPLE",      "n_inf": 0},
        ],
        "infractions": [
            {"codigo": "INF-226-001", "articulo": "Art. 226 CUCB", "descripcion": "Concentración del 21.3% en FIBRA (límite 20%)", "severidad": "leve", "fecha": "15 Abr 2024", "status": "SOLVENTADA"},
        ],
        "sanctions": [],
        "dictamen": {
            "resultado": "APROBADO",
            "strategy": "El asesor demuestra sólido entendimiento de los perfiles de riesgo y mantiene carteras adecuadamente diversificadas. Su práctica es consistente con las disposiciones CUCB.",
            "observations": "Se detectó una incidencia menor de concentración en FIBRA, solventada oportunamente. El expediente de un cliente requiere renovación de firma de costos.",
            "recommendations": "1. Renovar firma de revelación de costos del cliente TST-041 antes del 30 Jun 2026.\n2. Monitorear límites de concentración en FIBRA de forma trimestral.\n3. Mantener la práctica actual de documentación.",
            "sanctions_proposed": None, "fecha_dictamen": "28 Abr 2026",
        },
    },
    "ADV-002": {
        "advisor_id": "ADV-002", "name": "Patricia Vargas León",
        "license": "AMIB-67234", "category": "B", "years_experience": 4,
        "total_clients": 28, "portfolio_value_mxn": 42_000_000,
        "period": "Ene 2024 – Abr 2026", "risk_categories": _C2, "client_idoneidad": _IDO2,
        "operations": [
            {"folio": "OP-2024-0201", "fecha": "05 Ene 2024", "cliente": "Marco Salinas Díaz",  "instrumento": "ACCIONES",  "monto": 300_000, "resultado": "NO_CUMPLE",   "n_inf": 3},
            {"folio": "OP-2024-0398", "fecha": "20 Feb 2024", "cliente": "Elena Morán Ruiz",    "instrumento": "BONOS",     "monto":  80_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-0512", "fecha": "10 Mar 2024", "cliente": "Javier Peña Torres",  "instrumento": "DERIVADOS", "monto": 450_000, "resultado": "NO_CUMPLE",   "n_inf": 4},
            {"folio": "OP-2024-0634", "fecha": "25 Mar 2024", "cliente": "Sandra Lara Montes",  "instrumento": "FIBRA",     "monto": 220_000, "resultado": "ADVERTENCIA", "n_inf": 2},
            {"folio": "OP-2024-0891", "fecha": "14 May 2024", "cliente": "Andrés Campos Vera",  "instrumento": "CETES",     "monto":  65_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1102", "fecha": "30 Jun 2024", "cliente": "Lucía Fuentes Alba",  "instrumento": "ACCIONES",  "monto": 180_000, "resultado": "NO_CUMPLE",   "n_inf": 2},
        ],
        "infractions": [
            {"codigo": "INF-176-001", "articulo": "Art. 176 CUCB", "descripcion": "Instrumento fuera de perfil — ACCIONES para cliente conservador (Marco Salinas)",  "severidad": "grave",    "fecha": "05 Ene 2024", "status": "PENDIENTE"},
            {"codigo": "INF-210-001", "articulo": "Art. 210 CUCB", "descripcion": "Sin prueba de conocimiento para DERIVADOS (Javier Peña Torres)",                   "severidad": "grave",    "fecha": "10 Mar 2024", "status": "PENDIENTE"},
            {"codigo": "INF-195-001", "articulo": "Art. 195 CUCB", "descripcion": "Sin revelación de costos firmada — 3 expedientes",                                 "severidad": "moderada", "fecha": "31 Mar 2024", "status": "EN_PROCESO"},
            {"codigo": "INF-226-001", "articulo": "Art. 226 CUCB", "descripcion": "Concentración promedio del 27.4% en 5 operaciones",                                "severidad": "moderada", "fecha": "15 Abr 2024", "status": "EN_PROCESO"},
            {"codigo": "INF-087-001", "articulo": "Art. 87 CUCB",  "descripcion": "Revelación de riesgos no documentada — 2 operaciones",                             "severidad": "moderada", "fecha": "30 Jun 2024", "status": "PENDIENTE"},
        ],
        "sanctions": [],
        "dictamen": {
            "resultado": "OBSERVADO",
            "strategy": "La asesora presenta brechas relevantes en idoneidad y documentación regulatoria. Requiere intervención formativa inmediata y supervisión reforzada en operaciones de alto riesgo.",
            "observations": "5 infracciones activas, 2 de severidad grave relacionadas con idoneidad y conocimiento del producto. Tasa de no cumplimiento del 50% en operaciones de mayor riesgo.",
            "recommendations": "1. Capacitación obligatoria en idoneidad y CUCB antes del 31 May 2026.\n2. Revisión y actualización de todos los expedientes documentales antes del 15 Jun 2026.\n3. Supervisión diaria de nuevas instrucciones por contraloría durante 90 días.\n4. Restricción de operaciones en productos nivel ≥6 hasta solventar infracciones.",
            "sanctions_proposed": "Amonestación formal por infracciones Art. 176 y Art. 210 CUCB. Restricción temporal de operación en derivados.",
            "fecha_dictamen": "28 Abr 2026",
        },
    },
    "ADV-003": {
        "advisor_id": "ADV-003", "name": "Héctor Domínguez Cruz",
        "license": "AMIB-23891", "category": "C", "years_experience": 2,
        "total_clients": 15, "portfolio_value_mxn": 18_000_000,
        "period": "Ene 2024 – Abr 2026", "risk_categories": _C3, "client_idoneidad": _IDO3,
        "operations": [
            {"folio": "OP-2024-0055", "fecha": "08 Ene 2024", "cliente": "Rosa Espinoza Gil",    "instrumento": "DERIVADOS", "monto":   800_000, "resultado": "NO_CUMPLE", "n_inf": 5},
            {"folio": "OP-2024-0189", "fecha": "01 Feb 2024", "cliente": "Samuel Ortiz Mora",    "instrumento": "DERIVADOS", "monto": 1_200_000, "resultado": "NO_CUMPLE", "n_inf": 5},
            {"folio": "OP-2024-0302", "fecha": "22 Feb 2024", "cliente": "Irene Castro Vidal",   "instrumento": "ACCIONES",  "monto":   350_000, "resultado": "NO_CUMPLE", "n_inf": 3},
            {"folio": "OP-2024-0488", "fecha": "15 Mar 2024", "cliente": "Felipe Guerrero Ríos", "instrumento": "FIBRA",     "monto":   290_000, "resultado": "NO_CUMPLE", "n_inf": 2},
            {"folio": "OP-2024-0720", "fecha": "28 Abr 2024", "cliente": "Natalia Pedraza Sol",  "instrumento": "CETES",     "monto":    50_000, "resultado": "CUMPLE",    "n_inf": 0},
        ],
        "infractions": [
            {"codigo": "INF-176-001", "articulo": "Art. 176 CUCB", "descripcion": "Patrón sistemático: DERIVADOS colocados en 8 perfiles no aptos",              "severidad": "grave",    "fecha": "08 Ene 2024", "status": "PENDIENTE"},
            {"codigo": "INF-210-001", "articulo": "Art. 210 CUCB", "descripcion": "Sin prueba de conocimiento — 9 operaciones en productos complejos",             "severidad": "grave",    "fecha": "08 Ene 2024", "status": "PENDIENTE"},
            {"codigo": "INF-087-001", "articulo": "Art. 87 CUCB",  "descripcion": "Revelación de riesgos ausente en 8 expedientes",                               "severidad": "grave",    "fecha": "15 Feb 2024", "status": "PENDIENTE"},
            {"codigo": "INF-226-001", "articulo": "Art. 226 CUCB", "descripcion": "Concentración máxima del 62% en derivados — riesgo patrimonial grave",         "severidad": "grave",    "fecha": "01 Feb 2024", "status": "PENDIENTE"},
            {"codigo": "INF-195-001", "articulo": "Art. 195 CUCB", "descripcion": "Revelación de costos faltante en 10 expedientes",                              "severidad": "moderada", "fecha": "22 Feb 2024", "status": "PENDIENTE"},
            {"codigo": "INF-196-001", "articulo": "Art. 196 CUCB", "descripcion": "Trazabilidad deficiente — 3 instrucciones sin folio registrado",               "severidad": "moderada", "fecha": "15 Mar 2024", "status": "PENDIENTE"},
        ],
        "sanctions": [
            {"tipo": "Amonestación escrita", "fecha": "01 Abr 2024", "motivo": "Reincidencia en infracciones Art. 176 CUCB", "status": "FIRME"},
        ],
        "dictamen": {
            "resultado": "SANCIONADO",
            "strategy": "El asesor presenta patrón sistemático de incumplimiento con riesgo patrimonial para los clientes. La colocación reiterada de derivados en perfiles no aptos sugiere conducta deliberada o negligencia grave.",
            "observations": "6 infracciones activas, 4 de severidad grave. Tasa de no cumplimiento del 80%. Sanción previa sin efecto correctivo. Queja activa ante CONDUSEF.",
            "recommendations": "1. Suspensión preventiva de operaciones en derivados con efecto inmediato.\n2. Revisión integral de los 15 expedientes en un plazo máximo de 15 días.\n3. Asignación de tutor de cumplimiento durante 6 meses.\n4. Notificación a CNBV conforme Art. 217 CUCB.\n5. Evaluación de revocación de licencia si no hay mejora en 60 días.",
            "sanctions_proposed": "Suspensión temporal 30 días. Multa regulatoria propuesta. Reporte formal a CNBV. Revisión de idoneidad para continuar como asesor certificado AMIB.",
            "fecha_dictamen": "28 Abr 2026",
        },
    },
    "ADV-004": {
        "advisor_id": "ADV-004", "name": "Sofía Ramos Aguirre",
        "license": "AMIB-89012", "category": "A", "years_experience": 12,
        "total_clients": 75, "portfolio_value_mxn": 210_000_000,
        "period": "Ene 2024 – Abr 2026", "risk_categories": _C4, "client_idoneidad": _IDO4,
        "operations": [
            {"folio": "OP-2024-0901", "fecha": "10 Ene 2024", "cliente": "Daniela Flores Ríos",  "instrumento": "BONOS",     "monto":   500_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1089", "fecha": "28 Ene 2024", "cliente": "Arturo Medina Cruz",   "instrumento": "ACCIONES",  "monto": 1_200_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1234", "fecha": "15 Feb 2024", "cliente": "Valeria Santos López", "instrumento": "FIBRA",     "monto":   800_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1456", "fecha": "03 Mar 2024", "cliente": "Jorge Navarro Alva",   "instrumento": "DERIVADOS", "monto": 2_000_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1678", "fecha": "20 Mar 2024", "cliente": "Isabel Reyes Guzmán",  "instrumento": "CETES",     "monto":   300_000, "resultado": "CUMPLE",      "n_inf": 0},
            {"folio": "OP-2024-1890", "fecha": "08 Abr 2024", "cliente": "Pablo Jiménez Vera",   "instrumento": "EUROBONOS", "monto": 3_500_000, "resultado": "ADVERTENCIA", "n_inf": 1},
        ],
        "infractions": [
            {"codigo": "INF-226-001", "articulo": "Art. 226 CUCB", "descripcion": "Concentración del 17.2% en EUROBONOS — dentro de límite pero monitoreable", "severidad": "leve", "fecha": "08 Abr 2024", "status": "SOLVENTADA"},
        ],
        "sanctions": [],
        "dictamen": {
            "resultado": "APROBADO",
            "strategy": "La asesora exhibe el más alto estándar de cumplimiento regulatorio. Su práctica es referente de buenas prácticas para el equipo de asesores de la casa de bolsa.",
            "observations": "Una incidencia menor de carácter preventivo en concentración, solventada de forma proactiva. Gestión ejemplar de portafolios diversificados en el rango de $210M AUM.",
            "recommendations": "1. Continuar con la práctica actual de renovación preventiva de documentación.\n2. Compartir metodología de gestión con asesores en proceso de mejora.\n3. Revisión semestral estándar programada para Oct 2026.",
            "sanctions_proposed": None, "fecha_dictamen": "28 Abr 2026",
        },
    },
}


@advisor_bp.route("/advisor")
def advisor_page():
    return render_template("advisor.html")


@advisor_bp.route("/api/advisor/list")
def advisor_list():
    return jsonify([
        {
            "advisor_id":          e["advisor_id"],
            "name":                e["name"],
            "license":             e["license"],
            "category":            e["category"],
            "total_clients":       e["total_clients"],
            "portfolio_value_mxn": e["portfolio_value_mxn"],
            "score_final":         _score(e["risk_categories"]),
            "resultado":           e["dictamen"]["resultado"],
            "n_infractions":       len(e["infractions"]),
            "pct_clientes_alineados": e["client_idoneidad"]["pct_alineados"],
        }
        for e in EXPEDIENTES.values()
    ])


@advisor_bp.route("/api/advisor/<advisor_id>/expediente")
def get_expediente(advisor_id):
    if advisor_id not in EXPEDIENTES:
        return jsonify({"error": "Asesor no encontrado"}), 404
    e = EXPEDIENTES[advisor_id]
    return jsonify({**e, "score_final": _score(e["risk_categories"])})
