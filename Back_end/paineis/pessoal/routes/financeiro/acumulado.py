from fastapi import APIRouter
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira

router = APIRouter()

PATH_DADOS = "D:\\data_NU_bank"

def preparar_json(df):
    df_copy = df.copy()

    for col in df_copy.columns:
        if str(df_copy[col].dtype).startswith("period"):
            df_copy[col] = df_copy[col].astype(str)

    return df_copy

@router.get("/acumulado")
def acumulado():
    df = dados_bancarios(PATH_DADOS)
    df = preparar_base_financeira(df)

    df = df.sort_values("Data")

    df["ganhos_acumulados"] = df["ganhos"].cumsum()
    df["gastos_acumulados"] = df["gastos"].cumsum()
    df["saldo_acumulado"] = df["Valor"].cumsum()

    # 🔥 garante que mes_ref não quebre
    if "mes_ref" in df.columns:
        df["mes_ref"] = df["mes_ref"].astype(str)

    # 🔥 garante outros tipos (Period)
    df = preparar_json(df)

    # ✅ FastAPI já serializa automaticamente
    return df.to_dict(orient="records")