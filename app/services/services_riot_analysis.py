"""
Servicio de análisis de rendimiento en League of Legends.

Extrae estadísticas del participante por rol, calcula promedios y tendencias,
y genera feedback estructurado mediante análisis algorítmico determinista
(comparación contra benchmarks + tendencias personales).
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta, timezone
import structlog

from app.cruds import crud_riot_game, crud_user_riot_account, crud_riot_analysis
from app.models.models_riot_analysis import RiotAnalysis
from app.schemas import schemas_riot_analysis
from app.exceptions import exceptions_utils
from app.settings import settings

logger = structlog.get_logger(__name__)

# =============================================
# Métricas relevantes por rol
# =============================================

_BASE_METRICS = [
    "kills", "deaths", "assists", "goldEarned", "visionScore",
    "wardsPlaced", "wardsKilled", "totalDamageDealtToChampions",
    "totalMinionsKilled", "totalDamageTaken", "damageSelfMitigated",
]

_ROLE_EXTRA_METRICS: Dict[str, List[str]] = {
    "TOP": [
        "turretTakedowns", "soloKills", "damageSelfMitigated",
        "physicalDamageDealtToChampions", "magicDamageDealtToChampions",
        "longestTimeSpentLiving", "totalTimeSpentDead",
    ],
    "JUNGLE": [
        "dragonKills", "baronKills", "neutralMinionsKilled",
        "enemyJungleMonsterKills", "alliedJungleMonsterKills",
        "turretTakedowns", "objectivesStolen",
    ],
    "MIDDLE": [
        "soloKills", "turretTakedowns",
        "magicDamageDealtToChampions", "physicalDamageDealtToChampions",
        "longestTimeSpentLiving", "totalTimeSpentDead",
    ],
    "BOTTOM": [
        "largestCriticalStrike", "turretTakedowns",
        "physicalDamageDealtToChampions",
        "longestTimeSpentLiving", "totalTimeSpentDead",
        "doubleKills", "tripleKills", "quadraKills", "pentaKills",
    ],
    "UTILITY": [
        "totalHealsOnTeammates", "totalDamageShieldedOnTeammates",
        "detectorWardsPlaced", "timeCCingOthers",
        "longestTimeSpentLiving", "totalTimeSpentDead",
    ],
}

_CHALLENGE_METRICS: Dict[str, List[str]] = {
    "TOP": ["kda", "damagePerMinute", "goldPerMinute", "killParticipation",
            "turretPlatesTaken", "visionScorePerMinute", "soloKills",
            "damageTakenOnTeamPercentage", "teamDamagePercentage"],
    "JUNGLE": ["kda", "damagePerMinute", "goldPerMinute", "killParticipation",
               "dragonTakedowns", "baronTakedowns", "riftHeraldTakedowns",
               "visionScorePerMinute", "enemyJungleMonsterKills",
               "scuttleCrabKills", "teamDamagePercentage"],
    "MIDDLE": ["kda", "damagePerMinute", "goldPerMinute", "killParticipation",
               "soloKills", "skillshotsHit", "visionScorePerMinute",
               "teamDamagePercentage"],
    "BOTTOM": ["kda", "damagePerMinute", "goldPerMinute", "killParticipation",
               "visionScorePerMinute", "teamDamagePercentage"],
    "UTILITY": ["kda", "killParticipation", "visionScorePerMinute",
                "effectiveHealAndShielding", "saveAllyFromDeath",
                "enemyChampionImmobilizations", "teamDamagePercentage"],
}

# Benchmarks razonables por rol (valores promedio aceptables)
_ROLE_BENCHMARKS: Dict[str, Dict[str, float]] = {
    "TOP": {
        "kda": 2.5, "cs_per_min": 7.0, "goldPerMinute": 420,
        "damagePerMinute": 600, "visionScorePerMinute": 0.9,
        "deaths_avg": 5.0, "killParticipation": 0.50,
    },
    "JUNGLE": {
        "kda": 3.0, "cs_per_min": 5.5, "goldPerMinute": 400,
        "damagePerMinute": 500, "visionScorePerMinute": 1.2,
        "deaths_avg": 5.0, "killParticipation": 0.60,
        "dragonTakedowns": 2.0, "baronTakedowns": 0.5,
    },
    "MIDDLE": {
        "kda": 2.8, "cs_per_min": 7.5, "goldPerMinute": 430,
        "damagePerMinute": 650, "visionScorePerMinute": 0.9,
        "deaths_avg": 4.5, "killParticipation": 0.55,
    },
    "BOTTOM": {
        "kda": 3.0, "cs_per_min": 8.0, "goldPerMinute": 450,
        "damagePerMinute": 700, "visionScorePerMinute": 0.8,
        "deaths_avg": 4.0, "killParticipation": 0.55,
    },
    "UTILITY": {
        "kda": 3.5, "visionScorePerMinute": 2.5,
        "deaths_avg": 5.0, "killParticipation": 0.65,
        "effectiveHealAndShielding": 5000,
    },
}


# =============================================
# Traducción de métricas a español legible
# =============================================

_METRIC_TRANSLATIONS: Dict[str, str] = {
    # Base
    "kills": "Asesinatos",
    "deaths": "Muertes",
    "assists": "Asistencias",
    "goldEarned": "Oro obtenido",
    "visionScore": "Puntuación de visión",
    "wardsPlaced": "Centinelas colocados",
    "wardsKilled": "Centinelas destruidos",
    "totalDamageDealtToChampions": "Daño total a campeones",
    "totalMinionsKilled": "Súbditos eliminados",
    "totalDamageTaken": "Daño total recibido",
    "damageSelfMitigated": "Daño automitigado",
    # Extras por rol
    "turretTakedowns": "Torres derribadas",
    "soloKills": "Asesinatos en solitario",
    "physicalDamageDealtToChampions": "Daño físico a campeones",
    "magicDamageDealtToChampions": "Daño mágico a campeones",
    "longestTimeSpentLiving": "Mayor tiempo con vida",
    "totalTimeSpentDead": "Tiempo total muerto",
    "dragonKills": "Dragones eliminados",
    "baronKills": "Barones eliminados",
    "neutralMinionsKilled": "Monstruos neutrales eliminados",
    "enemyJungleMonsterKills": "Monstruos de jungla enemiga",
    "alliedJungleMonsterKills": "Monstruos de jungla aliada",
    "objectivesStolen": "Objetivos robados",
    "largestCriticalStrike": "Mayor golpe crítico",
    "doubleKills": "Doble asesinato",
    "tripleKills": "Triple asesinato",
    "quadraKills": "Cuádruple asesinato",
    "pentaKills": "Pentakill",
    "totalHealsOnTeammates": "Curación total a aliados",
    "totalDamageShieldedOnTeammates": "Escudo total a aliados",
    "detectorWardsPlaced": "Centinelas de control colocados",
    "timeCCingOthers": "Tiempo aplicando CC",
    # Challenges
    "kda": "KDA",
    "damagePerMinute": "Daño por minuto",
    "goldPerMinute": "Oro por minuto",
    "killParticipation": "Participación en asesinatos",
    "turretPlatesTaken": "Placas de torre tomadas",
    "visionScorePerMinute": "Visión por minuto",
    "damageTakenOnTeamPercentage": "% daño recibido del equipo",
    "teamDamagePercentage": "% daño del equipo",
    "dragonTakedowns": "Dragones derribados",
    "baronTakedowns": "Barones derribados",
    "riftHeraldTakedowns": "Heraldos del Rift derribados",
    "scuttleCrabKills": "Cangrejos de río eliminados",
    "skillshotsHit": "Habilidades acertadas",
    "effectiveHealAndShielding": "Curación y escudo efectivo",
    "saveAllyFromDeath": "Aliados salvados",
    "enemyChampionImmobilizations": "Inmovilizaciones a enemigos",
    # Calculadas
    "cs_per_min": "Súbditos por minuto",
    "game_duration_min": "Duración de partida",
    "deaths_avg": "Promedio de muertes",
    "win_rate": "Tasa de victoria",
}


def _translate_metric(metric: Optional[str]) -> Optional[str]:
    """Traduce el nombre de una métrica al español legible."""
    if not metric:
        return metric
    return _METRIC_TRANSLATIONS.get(metric, metric)


# =============================================
# Extracción de datos del participante
# =============================================


def _find_participant(match_data: dict, puuid: str) -> Optional[dict]:
    """Busca al participante por puuid dentro del JSON de la partida."""
    participants = match_data.get("info", {}).get("participants", [])
    for p in participants:
        if p.get("puuid") == puuid:
            return p
    return None


def _extract_participant_stats(
    participant: dict,
    role: str,
    game_duration_secs: int,
) -> Dict[str, Any]:
    """Extrae las métricas relevantes de un participante según su rol."""
    stats: Dict[str, Any] = {}

    # Métricas base directas
    for key in _BASE_METRICS:
        stats[key] = participant.get(key, 0)

    # Métricas extra según rol
    for key in _ROLE_EXTRA_METRICS.get(role, []):
        stats[key] = participant.get(key, 0)

    # Métricas de challenges
    challenges = participant.get("challenges", {})
    for key in _CHALLENGE_METRICS.get(role, []):
        stats[key] = challenges.get(key, 0)

    # Métricas calculadas
    game_minutes = max(game_duration_secs / 60, 1)
    stats["cs_per_min"] = round(
        (participant.get("totalMinionsKilled", 0) + participant.get("neutralMinionsKilled", 0))
        / game_minutes, 2
    )
    stats["game_duration_min"] = round(game_minutes, 1)
    stats["win"] = participant.get("win", False)
    stats["championName"] = participant.get("championName", "Desconocido")
    stats["teamPosition"] = participant.get("teamPosition", "")

    return stats


# =============================================
# Agregación de estadísticas
# =============================================


def _aggregate_stats(
    matches_stats: List[Dict[str, Any]],
    role: str,
) -> Dict[str, Any]:
    """Calcula promedios, mejores/peores valores y tendencias."""
    if not matches_stats:
        return {}

    n = len(matches_stats)

    # Campos numéricos a promediar (excluir los no numéricos)
    skip_keys = {"win", "championName", "teamPosition"}
    numeric_keys = [
        k for k in matches_stats[0]
        if k not in skip_keys and isinstance(matches_stats[0][k], (int, float))
    ]

    averages: Dict[str, float] = {}
    for key in numeric_keys:
        values = [m.get(key, 0) for m in matches_stats]
        averages[key] = round(sum(values) / n, 2)

    # Win rate
    wins = sum(1 for m in matches_stats if m.get("win"))
    win_rate = round(wins / n * 100, 1)

    # Tendencia: comparar primera mitad vs segunda mitad
    mid = n // 2
    if mid > 0:
        first_half = matches_stats[:mid]
        second_half = matches_stats[mid:]
        trends: Dict[str, str] = {}
        for key in numeric_keys:
            avg_first = sum(m.get(key, 0) for m in first_half) / len(first_half)
            avg_second = sum(m.get(key, 0) for m in second_half) / len(second_half)
            if avg_first == 0:
                continue
            change = ((avg_second - avg_first) / max(abs(avg_first), 0.01)) * 100
            if abs(change) > 5:
                trends[key] = f"{'↑' if change > 0 else '↓'} {abs(change):.0f}%"
        trends_summary = trends
    else:
        trends_summary = {}

    # Campeones más jugados
    champ_count: Dict[str, int] = {}
    for m in matches_stats:
        champ = m.get("championName", "?")
        champ_count[champ] = champ_count.get(champ, 0) + 1
    top_champs = sorted(champ_count.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "total_matches": n,
        "win_rate": win_rate,
        "averages": averages,
        "trends": trends_summary,
        "top_champions": top_champs,
        "benchmarks": _ROLE_BENCHMARKS.get(role, {}),
    }


# =============================================
# Métricas inversas (mayor = peor rendimiento)
# =============================================

_INVERSE_METRICS = {
    "deaths", "totalTimeSpentDead", "deaths_avg", "totalDamageTaken",
    "damageTakenOnTeamPercentage",
}

# =============================================
# Consejos específicos por métrica
# =============================================

_METRIC_TIPS: Dict[str, Dict[str, str]] = {
    "kda": {
        "good": "Mantienes un buen balance entre asesinatos, muertes y asistencias. Sigue priorizando intercambios favorables.",
        "bad": "Intenta reducir muertes innecesarias y participar más en peleas de equipo para mejorar tu KDA.",
    },
    "cs_per_min": {
        "good": "Tu farmeo es sólido. Aprovecha este ritmo para mantener ventaja de oro.",
        "bad": "Practica el último golpe a súbditos y evita perder oleadas por roams innecesarios.",
    },
    "damagePerMinute": {
        "good": "Tu daño por minuto es fuerte. Estás aprovechando bien las ventanas de pelea.",
        "bad": "Busca más intercambios en línea y participa activamente en escaramuzas para aumentar tu daño.",
    },
    "goldPerMinute": {
        "good": "Tu generación de oro es eficiente. Buen manejo de recursos y farmeo.",
        "bad": "Optimiza tu ruta de farmeo y evita tiempos muertos sin generar oro.",
    },
    "visionScorePerMinute": {
        "good": "Tu control de visión es destacable. Esto aporta mucho al equipo.",
        "bad": "Coloca más centinelas en zonas clave y compra centinelas de control regularmente.",
    },
    "killParticipation": {
        "good": "Participas activamente en las peleas del equipo. Excelente presencia en el mapa.",
        "bad": "Busca rotar más hacia peleas de equipo y objetivos para aumentar tu participación.",
    },
    "deaths": {
        "good": "Tu tasa de supervivencia es buena. Buen posicionamiento y toma de decisiones.",
        "bad": "Mueres demasiado. Revisa tu posicionamiento y evita peleas desfavorables.",
    },
    "deaths_avg": {
        "good": "Tu promedio de muertes es bajo, lo cual indica buen posicionamiento.",
        "bad": "Reduce tus muertes siendo más conservador con los intercambios y respetando la visión enemiga.",
    },
    "wardsPlaced": {
        "good": "Colocas buen número de centinelas, aportando visión al equipo.",
        "bad": "Necesitas colocar más centinelas. La visión gana partidas.",
    },
    "totalDamageDealtToChampions": {
        "good": "Tu daño total a campeones es alto. Estás cumpliendo tu rol de daño.",
        "bad": "Tu daño a campeones es bajo. Busca más intercambios y peleas.",
    },
    "soloKills": {
        "good": "Consigues asesinatos en solitario con frecuencia. Dominas los duelos en línea.",
        "bad": "Intenta buscar más oportunidades de asesinato en solitario cuando tengas ventaja.",
    },
    "dragonTakedowns": {
        "good": "Buen control de dragones. Tu presencia en objetivos es fuerte.",
        "bad": "Prioriza más los dragones. Mantén visión en la zona y coordina con el equipo.",
    },
    "baronTakedowns": {
        "good": "Buen control del Barón Nashor. Esto genera ventajas decisivas.",
        "bad": "Busca más oportunidades de Barón cuando el equipo enemigo esté debilitado.",
    },
    "effectiveHealAndShielding": {
        "good": "Tu curación y escudo efectivo es alto. Estás protegiendo bien a tus aliados.",
        "bad": "Necesitas curar y escudar más a tus aliados. Prioriza proteger al carry.",
    },
    "teamDamagePercentage": {
        "good": "Aportas un buen porcentaje del daño del equipo.",
        "bad": "Tu porcentaje de daño del equipo es bajo. Necesitas ser más agresivo.",
    },
    "damageSelfMitigated": {
        "good": "Mitigas mucho daño, cumpliendo bien tu rol de tanque/frontlane.",
        "bad": "Podrías absorber más daño por el equipo si te posicionas al frente en las peleas.",
    },
    "turretTakedowns": {
        "good": "Derriban torres contigo frecuentemente. Buen empuje de línea.",
        "bad": "Intenta convertir las ventajas de línea en torres destruidas.",
    },
    "neutralMinionsKilled": {
        "good": "Tu farmeo de jungla es eficiente. Buen ritmo de limpieza.",
        "bad": "Optimiza tu ruta de jungla para no perder campamentos.",
    },
    "enemyJungleMonsterKills": {
        "good": "Invades bien la jungla enemiga, generando presión.",
        "bad": "Busca oportunidades seguras para invadir la jungla enemiga cuando tengas ventaja.",
    },
    "totalTimeSpentDead": {
        "good": "Pasas poco tiempo muerto, lo que te permite seguir generando recursos.",
        "bad": "Pasas demasiado tiempo muerto. Reduce muertes tardías que tienen castigos más altos.",
    },
}


# =============================================
# Motor de análisis algorítmico
# =============================================


def _categorize_deviation(deviation: float, is_inverse: bool) -> str:
    """Asigna categoría según la desviación porcentual respecto al benchmark.
    Para métricas inversas el sentido se invierte."""
    if is_inverse:
        deviation = -deviation

    if deviation >= 30:
        return "excellent"
    if deviation >= 10:
        return "good"
    if deviation >= -10:
        return "acceptable"
    if deviation >= -30:
        return "needs_improvement"
    return "urgent"


def _evaluate_metrics(
    averages: Dict[str, float],
    benchmarks: Dict[str, float],
    trends: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Evalúa cada métrica que tenga benchmark y devuelve lista de evaluaciones ordenadas."""
    evaluations = []
    for metric, bench in benchmarks.items():
        avg = averages.get(metric)
        if avg is None or bench == 0:
            continue

        deviation = ((avg - bench) / abs(bench)) * 100
        is_inverse = metric in _INVERSE_METRICS
        category = _categorize_deviation(deviation, is_inverse)
        trend = trends.get(metric)

        evaluations.append({
            "metric": metric,
            "avg": avg,
            "benchmark": bench,
            "deviation": deviation,
            "category": category,
            "is_inverse": is_inverse,
            "trend": trend,
        })

    return evaluations


def _build_advice_text(ev: Dict[str, Any], is_strength: bool) -> str:
    """Genera texto de consejo para una métrica evaluada."""
    metric = ev["metric"]
    translated = _translate_metric(metric) or metric
    avg = ev["avg"]
    bench = ev["benchmark"]
    trend = ev["trend"]

    tips = _METRIC_TIPS.get(metric, {})
    tip = tips.get("good" if is_strength else "bad", "")

    # Formato del valor
    if isinstance(avg, float) and avg < 10:
        avg_str = f"{avg:.2f}"
        bench_str = f"{bench:.2f}"
    else:
        avg_str = f"{avg:.1f}"
        bench_str = f"{bench:.1f}"

    if is_strength:
        base = f"Tu {translated} ({avg_str}) supera la referencia ({bench_str})."
    else:
        if ev["is_inverse"]:
            base = f"Tu {translated} ({avg_str}) es mayor que la referencia ({bench_str})."
        else:
            base = f"Tu {translated} ({avg_str}) está por debajo de la referencia ({bench_str})."

    if trend:
        base += f" Tendencia reciente: {trend}."

    if tip:
        base += f" {tip}"

    return base


def _generate_analysis(
    aggregated: Dict[str, Any],
    advice_count: int = 5,
) -> Dict[str, Any]:
    """Genera fortalezas, mejoras y resumen de forma algorítmica."""
    avgs = aggregated.get("averages", {})
    benchmarks = aggregated.get("benchmarks", {})
    trends = aggregated.get("trends", {})
    win_rate = aggregated.get("win_rate", 0)

    evaluations = _evaluate_metrics(avgs, benchmarks, trends)

    # Separar fortalezas (>= good) y mejoras (<= acceptable)
    strength_cats = {"excellent", "good"}
    improvement_cats = {"urgent", "needs_improvement", "acceptable"}

    raw_strengths = sorted(
        [e for e in evaluations if e["category"] in strength_cats],
        key=lambda e: e["deviation"] if not e["is_inverse"] else -e["deviation"],
        reverse=True,
    )
    raw_improvements = sorted(
        [e for e in evaluations if e["category"] in improvement_cats],
        key=lambda e: e["deviation"] if not e["is_inverse"] else -e["deviation"],
    )

    strengths: List[schemas_riot_analysis.AnalysisAdvice] = []
    for ev in raw_strengths[:advice_count]:
        strengths.append(schemas_riot_analysis.AnalysisAdvice(
            text=_build_advice_text(ev, is_strength=True),
            category=ev["category"],
            metric=_translate_metric(ev["metric"]),
        ))

    improvements: List[schemas_riot_analysis.AnalysisAdvice] = []
    for ev in raw_improvements[:advice_count]:
        improvements.append(schemas_riot_analysis.AnalysisAdvice(
            text=_build_advice_text(ev, is_strength=False),
            category=ev["category"],
            metric=_translate_metric(ev["metric"]),
        ))

    # Resumen
    if win_rate >= 55:
        wr_text = f"Con un {win_rate}% de victorias estás por encima del promedio."
    elif win_rate >= 45:
        wr_text = f"Tu tasa de victorias ({win_rate}%) es estable."
    else:
        wr_text = f"Tu tasa de victorias ({win_rate}%) necesita mejorar."

    n_good = len([e for e in evaluations if e["category"] in strength_cats])
    n_bad = len([e for e in evaluations if e["category"] in {"urgent", "needs_improvement"}])

    if n_bad == 0:
        perf_text = "Tu rendimiento general es sólido en todas las métricas evaluadas."
    elif n_good > n_bad:
        perf_text = f"Tienes {n_good} métricas destacadas y {n_bad} áreas por mejorar."
    else:
        perf_text = f"Hay {n_bad} áreas que necesitan atención prioritaria."

    summary = f"{wr_text} {perf_text}"

    return {
        "strengths": strengths,
        "improvements": improvements,
        "summary": summary,
    }


# =============================================
# Función principal del servicio
# =============================================


def _rebuild_response_from_db(analysis: RiotAnalysis) -> schemas_riot_analysis.RiotAnalysisResponse:
    """Reconstruye la respuesta Pydantic a partir de un análisis almacenado en BD."""
    role_analyses = []
    for ra in analysis.role_analyses:
        strengths = [schemas_riot_analysis.AnalysisAdvice(**s) for s in (ra.strengths or [])]
        improvements = [schemas_riot_analysis.AnalysisAdvice(**i) for i in (ra.improvements or [])]
        role_analyses.append(schemas_riot_analysis.RiotRoleAnalysis(
            role=ra.role,
            matches_analyzed=ra.matches_analyzed,
            strengths=strengths,
            improvements=improvements,
            summary=ra.summary,
        ))

    return schemas_riot_analysis.RiotAnalysisResponse(
        puuid=analysis.riot_id,
        gamertag=analysis.gamertag,
        total_matches_reviewed=analysis.total_matches_reviewed,
        analyses=role_analyses,
        detail=analysis.detail,
    )


def _analyze_single_role(
    role: str,
    matches: list,
    puuid: str,
) -> Optional[schemas_riot_analysis.RiotRoleAnalysis]:
    """Analiza un rol individual a partir de las partidas ya cargadas.
    Devuelve None si no hay partidas para ese rol."""
    role_stats: List[Dict[str, Any]] = []
    for match in matches:
        data = match.data
        participant = _find_participant(data, puuid)
        if not participant:
            continue

        if participant.get("teamPosition", "") != role:
            continue

        game_duration = data.get("info", {}).get("gameDuration", 0)
        stats = _extract_participant_stats(participant, role, game_duration)
        role_stats.append(stats)

    if not role_stats:
        return None

    aggregated = _aggregate_stats(role_stats, role)
    analysis = _generate_analysis(aggregated, advice_count=5)

    return schemas_riot_analysis.RiotRoleAnalysis(
        role=role,
        matches_analyzed=len(role_stats),
        strengths=analysis["strengths"],
        improvements=analysis["improvements"],
        summary=analysis["summary"],
    )


async def analyze_performance(
    puuid: str,
    roles: List[str],
    match_count: int,
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository,
    game_details_repo: crud_riot_game.RiotGameDetailsRepository,
    analysis_repo: crud_riot_analysis.RiotAnalysisRepository,
) -> schemas_riot_analysis.RiotAnalysisResponse:
    """
    Analiza el rendimiento de una cuenta Riot en múltiples roles.

    1. Busca la cuenta Riot por puuid.
    2. Carga las últimas N partidas de la BD.
    3. Para cada rol solicitado, filtra, agrega y genera análisis.
    4. Devuelve la lista de análisis por rol.
    """

    # 1. Buscar cuenta Riot por puuid
    riot_account = await riot_account_repo.get_user_riot_account_by_riot_id(puuid)
    if not riot_account:
        raise exceptions_utils.NotFoundException(
            detail=f"No se encontró una cuenta Riot vinculada con el PUUID proporcionado"
        )
    gamertag = riot_account.gamertag or "Jugador"
    user_id = riot_account.user_id

    # Verificar si existe un análisis reciente dentro del cooldown
    review = await analysis_repo.get_review(user_id=user_id, riot_id=puuid)
    if review:
        cooldown = timedelta(minutes=settings.ANALYSIS_COOLDOWN_MINUTES)
        elapsed = datetime.now(timezone.utc) - review.last_analysis_at.replace(tzinfo=timezone.utc)
        if elapsed < cooldown:
            cached = await analysis_repo.get_last_analysis(user_id=user_id, riot_id=puuid)
            if cached:
                logger.info("analysis_cache_hit", puuid=puuid, user_id=user_id)
                return _rebuild_response_from_db(cached)

    _NO_DATA_MESSAGE = (
        "Debes de jugar a lo menos 5 partidas ranked en las posiciones "
        "seleccionadas para poder realizar un analisis idoneo"
    )

    # 2. Cargar partidas recientes
    matches = await game_details_repo.get_recent_by_user_id(user_id, limit=match_count)
    if not matches:
        return schemas_riot_analysis.RiotAnalysisResponse(
            puuid=puuid,
            gamertag=gamertag,
            total_matches_reviewed=0,
            analyses=[],
            detail=_NO_DATA_MESSAGE,
        )

    # 3. Analizar cada rol solicitado
    analyses: List[schemas_riot_analysis.RiotRoleAnalysis] = []
    for role in roles:
        result = _analyze_single_role(role, matches, puuid)
        if result:
            analyses.append(result)

    if not analyses:
        return schemas_riot_analysis.RiotAnalysisResponse(
            puuid=puuid,
            gamertag=gamertag,
            total_matches_reviewed=len(matches),
            analyses=[],
            detail=_NO_DATA_MESSAGE,
        )

    logger.info(
        "analysis_completed",
        puuid=puuid,
        roles=[a.role for a in analyses],
        total_matches=len(matches),
    )

    response = schemas_riot_analysis.RiotAnalysisResponse(
        puuid=puuid,
        gamertag=gamertag,
        total_matches_reviewed=len(matches),
        analyses=analyses,
    )

    # Guardar análisis en BD y actualizar registro de revisión
    await analysis_repo.save_analysis(user_id=user_id, response=response)
    await analysis_repo.upsert_review(user_id=user_id, riot_id=puuid)

    return response
