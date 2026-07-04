from Back_end.data.categorias import categorizar
from Back_end.data.repository import dados_bancarios
import pandas as pd

def preparar_base_financeira(df):
    df = df.copy()
    df['Data'] = pd.to_datetime(df['Data'], errors='coerce') # Corrige o nome da coluna (Data com D maiúsculo)
    df['mes_ref'] = df['Data'].dt.to_period('M') # Cria referência mensal
    df['ganhos'] = df['Valor'].where(df['Valor'] > 0, 0) # Separação de ganhos e gastos
    df['gastos'] = df['Valor'].where(df['Valor'] < 0, 0).abs()
    df["categoria"] = df["Descrição"].apply(categorizar)

    return df