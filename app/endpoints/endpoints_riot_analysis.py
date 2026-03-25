from fastapi import APIRouter, Depends, HTTPException, status
from slowapi.util import get_remote_address
from slowapi import Limiter

from app.schemas import schemas_riot_analysis, schemas_auth
from app.services import services_riot_analysis
from app.cruds import crud_riot_game, crud_user_riot_account, crud_riot_analysis
from app.dependency import dependency_auth, dependency_user_riot_account, dependency_riot_game, dependency_riot_analysis
from app.exceptions import exceptions_utils

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post(
    "/riot/analysis",
    response_model=schemas_riot_analysis.RiotAnalysisResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
        500: {"model": exceptions_utils.ServerErrorResponse},
    },
    summary="Análisis de rendimiento en LoL",
    description="Analiza las últimas partidas de una cuenta Riot en uno o más roles de League of Legends. "
                "Genera un informe con fortalezas y áreas de mejora para cada rol solicitado.",
)
async def analyze_riot_performance(
    request: schemas_riot_analysis.RiotAnalysisRequest,
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    riot_account_repo: crud_user_riot_account.UserRiotAccountRepository = Depends(
        dependency_user_riot_account.get_user_riot_account_repository
    ),
    game_details_repo: crud_riot_game.RiotGameDetailsRepository = Depends(
        dependency_riot_game.get_riot_game_details_repository
    ),
    analysis_repo: crud_riot_analysis.RiotAnalysisRepository = Depends(
        dependency_riot_analysis.get_riot_analysis_repository
    ),
) -> schemas_riot_analysis.RiotAnalysisResponse:
    try:
        return await services_riot_analysis.analyze_performance(
            puuid=request.puuid,
            roles=[r.value for r in request.roles],
            match_count=request.match_count,
            riot_account_repo=riot_account_repo,
            game_details_repo=game_details_repo,
            analysis_repo=analysis_repo,
        )
    except exceptions_utils.NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.detail)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al generar el análisis: {str(e)}",
        )


@router.get(
    "/riot/analysis/history",
    response_model=schemas_riot_analysis.AnalysisHistoryResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": exceptions_utils.UnauthorizedErrorResponse},
        404: {"model": exceptions_utils.NotFoundErrorResponse},
    },
    summary="Historial de análisis del usuario",
    description="Devuelve todas las revisiones de análisis realizadas al usuario autenticado, "
                "incluyendo fortalezas y mejoras por cada rol en cada revisión.",
)
async def get_analysis_history(
    current_user: schemas_auth.AuthenticatedUser = Depends(dependency_auth.get_current_user),
    analysis_repo: crud_riot_analysis.RiotAnalysisRepository = Depends(
        dependency_riot_analysis.get_riot_analysis_repository
    ),
) -> schemas_riot_analysis.AnalysisHistoryResponse:
    analyses = await analysis_repo.get_all_analyses_by_user(user_id=current_user.id)
    if not analyses:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron análisis para este usuario",
        )

    first = analyses[0]
    history = []
    for a in analyses:
        roles = [
            schemas_riot_analysis.AnalysisHistoryRoleDetail(
                role=ra.role,
                matches_analyzed=ra.matches_analyzed,
                created_at=ra.created_at,
                strengths=[schemas_riot_analysis.AnalysisAdvice(**s) for s in (ra.strengths or [])],
                improvements=[schemas_riot_analysis.AnalysisAdvice(**i) for i in (ra.improvements or [])],
            )
            for ra in a.role_analyses
        ]
        history.append(
            schemas_riot_analysis.AnalysisHistoryEntry(
                puuid=a.riot_id,
                gamertag=a.gamertag,
                analyzed_at=a.analyzed_at,
                total_matches_reviewed=a.total_matches_reviewed,
                roles=roles,
            )
        )

    return schemas_riot_analysis.AnalysisHistoryResponse(
        puuid=first.riot_id,
        gamertag=first.gamertag,
        total_reviews=len(history),
        history=history,
    )
