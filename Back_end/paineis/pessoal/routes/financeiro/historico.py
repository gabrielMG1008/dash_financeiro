from fastapi import APIRouter
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira

router = APIRouter()

PATH_DADOS = "D:\\data_NU_bank"

@router.get("/historico")
def historico():
    df = dados_bancarios(PATH_DADOS)
    df = preparar_base_financeira(df)

    df_mensal = (
        df.groupby("mes_ref")
        .agg({"ganhos": "sum", "gastos": "sum"})
        .reset_index()
    )

    df_mensal["mes_ref"] = df_mensal["mes_ref"].astype(str)

    return df_mensal.to_dict(orient="records")