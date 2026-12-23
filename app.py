import time
_t0 = time.perf_counter()

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import pandas as pd
import os
from Back_end.data.dados_cache import carregar_df
from Back_end.data.repository import dados_bancarios
from Back_end.treatment.treatment import preparar_base_financeira
from Back_end.paineis.pessoal.services.calculos import *
from Back_end.paineis.investimento.routes.routes import bp as investimentos_bp
from Back_end.paineis.metas.routes import bp as metas_bp
from Back_end.paineis.central.routes import bp as central_bp
from Back_end.paineis.simulador.routes import bp as simulador_bp
from Back_end.data.faturas import historico_gastos_fatura, projecao_gastos_futuros

# ── Caminhos ──────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "Front_end")

app = Flask(__name__, static_folder=None)
CORS(app)

# ── Dados ─────────────────────────────────────────────────
PATH_DADOS = r"F:\\Extratos\\data_NU_bank"
df = carregar_df(PATH_DADOS)
 
# ── Blueprints ────────────────────────────────────────────
app.register_blueprint(investimentos_bp, url_prefix="/investimentos")

# ══════════════════════════════════════════════════════════
#  ROTAS DE FRONTEND
# ══════════════════════════════════════════════════════════

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/css/<path:filename>")
def css(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, "css"), filename)

@app.route("/js/<path:filename>")
def js(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, "js"), filename)

@app.route("/vendor/<path:filename>")
def vendor(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, "vendor"), filename)


# ══════════════════════════════════════════════════════════
#  ROTAS DE API — FINANCEIRO
# ══════════════════════════════════════════════════════════

@app.route("/financeiro/resumo")
def resumo():
    mes = request.args.get("mes")
    mes_ref = pd.Period(mes, freq="M")

    return jsonify({
        "ganhos_mes":                 ganhos_mes(df, mes_ref),
        "gastos_mes":                 gastos_mes(df, mes_ref),
        "saldo_atual":                saldo_atual(df),
        "variacao_saldo":             variacao_saldo(df, mes_ref),
        "variacao_ganhos":            variacao_ganhos(df, mes_ref),
        "variacao_percentual_ganhos": variacao_percentual_ganhos(df, mes_ref),
        "variacao_gastos":            variacao_gastos(df, mes_ref),
        "variacao_percentual_gastos": variacao_percentual_gastos(df, mes_ref),
        "fluxo_liquido":              fluxo_liquido(df, mes_ref),
        "taxa_gasto":                 taxa_gasto(df, mes_ref),
        "taxa_economia":              taxa_economia(df, mes_ref),
        "custo_vida":                 custo_vida(df),
        "meta_gasto":                 meta_gasto(df),
    })


@app.route("/financeiro/historico")
def historico():
    df_mensal = (
        df.groupby("mes_ref")
        .agg({"ganhos": "sum", "gastos": "sum"})
        .reset_index()
    )
    df_mensal["mes_ref"] = df_mensal["mes_ref"].astype(str)
    return jsonify(df_mensal.to_dict(orient="records"))


@app.route("/financeiro/historico/detalhado")
def historico_detalhado():
    """
    Retorna por mês: ganhos, gastos, maior ganho (valor+categoria),
    maior gasto (valor+categoria) — usado pelo tooltip do gráfico histórico.
    """
    resultado = []

    meses = sorted(df["mes_ref"].dropna().unique())

    for mes in meses:
        df_mes = df[df["mes_ref"] == mes]

        # Maior ganho do mês
        df_ganhos = df_mes[df_mes["ganhos"] > 0]
        if not df_ganhos.empty:
            idx             = df_ganhos["ganhos"].idxmax()
            maior_ganho_val = float(df_ganhos.loc[idx, "ganhos"])
            maior_ganho_cat = df_ganhos.loc[idx, "categoria"]
        else:
            maior_ganho_val, maior_ganho_cat = 0.0, "—"

        # Maior gasto do mês
        df_gastos = df_mes[df_mes["gastos"] > 0]
        if not df_gastos.empty:
            idx             = df_gastos["gastos"].idxmax()
            maior_gasto_val = float(df_gastos.loc[idx, "gastos"])
            maior_gasto_cat = df_gastos.loc[idx, "categoria"]
        else:
            maior_gasto_val, maior_gasto_cat = 0.0, "—"

        resultado.append({
            "mes_ref":         str(mes),
            "ganhos":          float(df_mes["ganhos"].sum()),
            "gastos":          float(df_mes["gastos"].sum()),
            "maior_ganho_val": maior_ganho_val,
            "maior_ganho_cat": maior_ganho_cat,
            "maior_gasto_val": maior_gasto_val,
            "maior_gasto_cat": maior_gasto_cat,
        })

    return jsonify(resultado)


@app.route("/financeiro/acumulado")
def acumulado():
    df_mensal = (
        df.groupby("mes_ref")
        .agg({"ganhos": "sum", "gastos": "sum", "Valor": "sum"})
        .reset_index()
        .sort_index()
    )
    df_mensal["ganhos_acumulados"] = df_mensal["ganhos"].cumsum()
    df_mensal["gastos_acumulados"] = df_mensal["gastos"].cumsum()
    df_mensal["saldo_acumulado"]   = df_mensal["Valor"].cumsum()
    df_mensal["mes_ref"]           = df_mensal["mes_ref"].astype(str)

    return jsonify(df_mensal.to_dict(orient="records"))


@app.route("/financeiro/analise")
def analise():
    return jsonify({
        "volatilidade":           volatilidade(df),
        "reserva_seguranca":      reserva_seguranca(df),
        "crescimento_patrimonio": crescimento_patrimonio(df)
    })


@app.route("/financeiro/relatorio")
def relatorio():
    """
    Relatório de ganhos ou gastos: descrição, categoria, valor e data.
    Parâmetros: tipo=ganhos|gastos, inicio=YYYY-MM-DD (opcional), fim=YYYY-MM-DD (opcional).
    Vem ordenado do maior valor para o menor.
    """
    tipo   = request.args.get("tipo", "gastos")
    inicio = request.args.get("inicio")
    fim    = request.args.get("fim")

    if tipo not in ("ganhos", "gastos"):
        return jsonify({"erro": "tipo deve ser 'ganhos' ou 'gastos'"}), 400

    try:
        dados = df[(df[tipo] > 0) & df["Data"].notna()].copy()

        if inicio:
            dados = dados[dados["Data"] >= pd.to_datetime(inicio)]
        if fim:
            # inclui o dia final inteiro
            dados = dados[dados["Data"] < pd.to_datetime(fim) + pd.Timedelta(days=1)]

        dados = dados.sort_values(tipo, ascending=False)

        itens = [
            {
                "descricao": str(row["Descrição"]) if pd.notna(row["Descrição"]) else "—",
                "categoria": row["categoria"],
                "valor":     round(float(row[tipo]), 2),
                "data":      row["Data"].strftime("%Y-%m-%d"),
            }
            for _, row in dados.iterrows()
        ]

        return jsonify({
            "tipo":       tipo,
            "quantidade": len(itens),
            "total":      round(float(dados[tipo].sum()), 2),
            "itens":      itens,
        })
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/financeiro/fatura/historico")
def fatura_historico():
    """Histórico mensal de gastos na fatura do cartão."""
    try:
        return jsonify(historico_gastos_fatura())
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route("/financeiro/fatura/projecao")
def fatura_projecao():
    """
    Projeção de gastos futuros com base nas faturas
    já baixadas (inclui parcelas futuras conhecidas).
    """
    mes = request.args.get("mes")
    if not mes:
        from datetime import date
        mes = date.today().strftime("%Y-%m")
 
    try:
        return jsonify(projecao_gastos_futuros(mes))
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


app.register_blueprint(metas_bp, url_prefix="/metas")
app.register_blueprint(central_bp, url_prefix="/central")
app.register_blueprint(simulador_bp, url_prefix="/simulador")

# ══════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys
    app.run(debug="--sem-debug" not in sys.argv)

print(f"[inicio] pronto para receber acessos em {time.perf_counter() - _t0:.1f}s")