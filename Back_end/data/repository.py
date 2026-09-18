import os
import pandas as pd
import re

# FUNÇÃO PARA CONVERTER MESES PT -> EN
def traduz_mes(data_str):
    meses = {
        "JAN": "JAN",
        "FEV": "FEB",
        "MAR": "MAR",
        "ABR": "APR",
        "MAI": "MAY",
        "JUN": "JUN",
        "JUL": "JUL",
        "AGO": "AUG",
        "SET": "SEP",
        "OUT": "OCT",
        "NOV": "NOV",
        "DEZ": "DEC",
    }

    mes = data_str[2:5]
    return data_str.replace(mes, meses.get(mes, mes))

# EXTRAI DATA INÍCIO E FIM DO NOME DO ARQUIVO
def data_mes_ano(nome_arquivo):
    padrao = r'(\d{2}[A-Z]{3}\d{4})'
    datas = re.findall(padrao, nome_arquivo)

    if len(datas) >= 2:
        try:
            data_inicio_str = traduz_mes(datas[0])
            data_fim_str = traduz_mes(datas[1])

            data_inicio = pd.to_datetime(data_inicio_str, format="%d%b%Y")
            data_fim = pd.to_datetime(data_fim_str, format="%d%b%Y")

            return data_inicio, data_fim

        except Exception as e:
            print(f"⚠️ Erro ao converter datas do arquivo {nome_arquivo}: {e}")

    return None, None

# FUNÇÃO PRINCIPAL
def dados_bancarios(pasta):
    lista_dfs = []

    for arquivo in os.listdir(pasta):
        if arquivo.endswith(".csv"):
            caminho = os.path.join(pasta, arquivo)

            try:
                df = pd.read_csv(caminho)
                df["arquivo"] = arquivo

                # DATA DA TRANSAÇÃO
                df["Data"] = pd.to_datetime(
                    df["Data"],
                    dayfirst=True,
                    errors="coerce"
                )

                # DATA MENSAL NORMALIZADA
                df["data_inicio"] = (
                    df["Data"]
                    .dt.to_period("M")
                    .dt.to_timestamp()
                )

                lista_dfs.append(df)

            except Exception as e:
                print(f"❌ Erro ao ler {arquivo}: {e}")

    if lista_dfs:
        return pd.concat(lista_dfs, ignore_index=True)
    else:
        return pd.DataFrame()


# COMPLETA CALENDÁRIO MENSAL
def completar_meses(df, inicio="2023-01-01"):
    fim = pd.Timestamp.today().normalize()

    calendario = pd.date_range(
        start=inicio,
        end=fim,
        freq="MS"
    )

    df_meses = pd.DataFrame({"data_inicio": calendario})

    df_completo = df_meses.merge(
        df,
        on="data_inicio",
        how="left"
    )

    # valores vazios viram zero
    colunas_valor = ["Valor", "ganhos", "gastos"]
    for col in colunas_valor:
        if col in df_completo.columns:
            df_completo[col] = df_completo[col].fillna(0)

    return df_completo.sort_values("data_inicio")


# BLOCO DE TESTE
if __name__ == "__main__":
    pasta = "F:\\Extratos\\data_NU_bank"

    df_final = dados_bancarios(pasta)

    # garante meses contínuos
    df_final = completar_meses(df_final, inicio="2023-01-01")

    print("\n✅ Resultado final:")
    print(df_final.head(10))

    colunas_esperadas = {"arquivo", "data_inicio", "data_fim"}
    if colunas_esperadas.issubset(df_final.columns):
        print("\n👍 As colunas esperadas estão presentes!")
    else:
        print("\n⚠️ Faltam colunas esperadas no resultado.")

    print("\n📅 Datas extraídas (mês a mês):")
    print(
        df_final[["data_inicio"]]
        .drop_duplicates()
        .sort_values("data_inicio")
    )