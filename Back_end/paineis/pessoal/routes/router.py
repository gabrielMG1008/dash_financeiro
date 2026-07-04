from fastapi import APIRouter

from Back_end.paineis.pessoal.routes.financeiro.resumo import router as resumo_router
from Back_end.paineis.pessoal.routes.financeiro.historico import router as historico_router
from Back_end.paineis.pessoal.routes.financeiro.acumulado import router as acumulado_router
from Back_end.paineis.pessoal.routes.financeiro.analise import router as analise_router

router = APIRouter()

router.include_router(resumo_router, prefix="/financeiro")
router.include_router(historico_router, prefix="/financeiro")
router.include_router(acumulado_router, prefix="/financeiro")
router.include_router(analise_router, prefix="/financeiro")