from fastapi import APIRouter
import pandas as pd
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira
from Back_end.paineis.pessoal.services.calculos import *

router = APIRouter()

PATH_DADOS = "D:\\data_NU_bank"

@router.get("/analise")
def analise(mes: str):
    df = dados_bancarios(PATH_DADOS)
    df = preparar_base_financeira(df)

    mes_ref = pd.Period(mes, freq="M")

    return {
        "volatilidade": volatilidade(df),
        "maior_gasto": maior_gasto(df),
        "frequencia_gastos": frequencia_gastos(df),
        "ticket_medio": ticket_medio(df),
        "crescimento_ganhos": crescimento_ganhos(df, mes_ref),
        "crescimento_gastos": crescimento_gastos(df, mes_ref),
        "desvio_media": desvio_media(df, mes_ref),
        "aderencia_meta": aderencia_meta(df, mes_ref),
        "crescimento_patrimonio": crescimento_patrimonio(df),
        "reserva_seguranca": reserva_seguranca(df)
    }