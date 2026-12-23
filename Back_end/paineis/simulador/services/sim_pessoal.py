# ═══════════════════════════════════════════
#  SIMULADOR — "E se eu comprar isso?" (gasto pessoal)
#
#  Para compras que não dão retorno financeiro (celular,
#  viagem, móvel…): mostra o efeito no saldo, na reserva de
#  segurança, nas metas, nas faturas dos próximos meses e
#  quanto esse dinheiro viraria se fosse investido no CDI.
#  Nada é salvo. Tudo calculado aqui no computador.
# ═══════════════════════════════════════════
from datetime import date

import requests

from Back_end.data.dados_cache import carregar_df
from Back_end.data.faturas import projecao_gastos_futuros
from Back_end.paineis.metas.repository import listar as listar_metas
from Back_end.paineis.metas.services.calculos import progresso_objetivo
from Back_end.paineis.pessoal.services.calculos import saldo_atual, custo_vida, reserva_seguranca

PATH_DADOS = r"F:\\Extratos\\data_NU_bank"
LIMITE_PARCELAS = 0.30    # parcelas acima de 30% da renda do mês = sinal amarelo


def _cdi_ano() -> float | None:
    try:
        r = requests.get("https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json", timeout=10)
        r.raise_for_status()
        return float(str(r.json()[-1]["valor"]).replace(",", ".")) / 100
    except Exception:
        return None


def _parcela(valor: float, n: int, juros_mes: float) -> float:
    if juros_mes <= 0:
        return valor / n
    i = juros_mes
    return valor * i / (1 - (1 + i) ** -n)


def _mes_mais(mes: str, k: int) -> str:
    a, m = map(int, mes.split("-"))
    m += k
    a += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{a:04d}-{m:02d}"


def simular_compra_pessoal(valor: float, forma: str = "avista", parcelas: int = 1,
                           juros_mes_pct: float = 0.0, descricao: str = "") -> dict:
    if valor <= 0:
        raise ValueError("informe o valor da compra")
    parcelado = forma == "parcelado" and parcelas > 1
    n = parcelas if parcelado else 1
    juros = max(juros_mes_pct, 0) / 100

    df = carregar_df(PATH_DADOS)
    saldo   = float(saldo_atual(df))
    custo   = float(custo_vida(df))
    reserva = float(reserva_seguranca(df))
    mensal_ganhos = df.groupby("mes_ref")["ganhos"].sum().sort_index().tail(6)
    renda   = float(mensal_ganhos.mean()) if not mensal_ganhos.empty else 0.0
    sobra   = renda - custo

    parcela = _parcela(valor, n, juros) if parcelado else valor
    total   = parcela * n
    juros_pagos = total - valor

    # Saldo e reserva logo depois da compra (à vista sai tudo; parcelado, a 1ª parcela)
    sai_agora = valor if not parcelado else parcela
    saldo_depois = saldo - sai_agora

    # Faturas dos próximos meses: o que já está parcelado + a nova parcela
    hoje = date.today().strftime("%Y-%m")
    try:
        futuras = {f["mes_ref"]: f["total_gasto"] for f in projecao_gastos_futuros(hoje)}
    except Exception:
        futuras = {}
    meses = []
    if parcelado:
        for k in range(1, n + 1):
            mes = _mes_mais(hoje, k)
            ja = float(futuras.get(mes, 0))
            comp = (ja + parcela) / renda * 100 if renda else None
            meses.append({"mes": mes, "ja_comprometido": round(ja, 2), "nova_parcela": round(parcela, 2),
                          "total": round(ja + parcela, 2),
                          "pct_renda": round(comp, 1) if comp is not None else None,
                          "alerta": comp is not None and comp > LIMITE_PARCELAS * 100})

    # Metas: o progresso usa o saldo da conta, então a compra mexe nele
    metas = []
    try:
        for o in listar_metas():
            if o.concluido or not o.tem_valor:
                continue
            a = progresso_objetivo(o, saldo)
            d = progresso_objetivo(o, max(saldo - (valor if not parcelado else total), 0))
            if a["progresso_pct"] != d["progresso_pct"]:
                metas.append({"nome": o.nome, "antes_pct": a["progresso_pct"], "depois_pct": d["progresso_pct"]})
    except Exception as e:
        metas = [{"erro": str(e)}]

    # Custo de oportunidade: o mesmo valor aplicado a 100% do CDI (bruto)
    cdi = _cdi_ano()
    oportunidade = None
    if cdi:
        oportunidade = {"cdi_ano_pct": round(cdi * 100, 2),
                        **{f"em_{a}_anos": round(valor * (1 + cdi) ** a, 2) for a in (1, 3, 5)}}

    return {
        "descricao": descricao[:80], "valor": round(valor, 2),
        "forma": "parcelado" if parcelado else "avista", "parcelas": n,
        "juros_mes_pct": round(juros * 100, 2), "parcela": round(parcela, 2),
        "total_pago": round(total, 2), "juros_pagos": round(juros_pagos, 2),
        "saldo_antes": round(saldo, 2), "saldo_depois": round(saldo_depois, 2),
        "reserva_seguranca": round(reserva, 2),
        "meses_de_reserva_antes": round(saldo / custo, 1) if custo else None,
        "meses_de_reserva_depois": round(saldo_depois / custo, 1) if custo else None,
        "renda_media": round(renda, 2), "custo_vida": round(custo, 2), "sobra_media": round(sobra, 2),
        "meses_de_sobra": round(valor / sobra, 1) if sobra > 0 else None,
        "dias_de_renda": round(valor / (renda / 30), 1) if renda > 0 else None,
        "pct_renda_mes": round(valor / renda * 100, 1) if renda else None,
        "faturas": meses, "metas": metas, "oportunidade": oportunidade,
    }
