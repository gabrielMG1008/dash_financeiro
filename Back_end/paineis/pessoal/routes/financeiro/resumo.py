from fastapi import APIRouter
import pandas as pd
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira
from Back_end.paineis.pessoal.services.calculos import *

router = APIRouter()

PATH_DADOS = "D:\\data_NU_bank"

@router.get("/resumo")
def resumo(mes: str):
    df = dados_bancarios(PATH_DADOS)
    df = preparar_base_financeira(df)

    mes_ref = pd.Period(mes, freq="M")

    return {
        "saldo_atual": saldo_atual(df),
        "variacao_saldo": variacao_saldo(df, mes_ref),
        "ganhos_mes": ganhos_mes(df, mes_ref),
        "gastos_mes": gastos_mes(df, mes_ref),
        "variacao_gastos": variacao_gastos(df, mes_ref),
        "variacao_percentual_gastos": variacao_percentual_gastos(df, mes_ref),
        "fluxo_liquido": fluxo_liquido(df, mes_ref),
        "taxa_economia": taxa_economia(df, mes_ref),
        "taxa_gasto": taxa_gasto(df, mes_ref),
        "custo_vida": custo_vida(df, mes_ref),
        "variacao_ganhos": variacao_ganhos(df, mes_ref),
        "variacao_percentual_ganhos": variacao_percentual_ganhos(df, mes_ref),
    }