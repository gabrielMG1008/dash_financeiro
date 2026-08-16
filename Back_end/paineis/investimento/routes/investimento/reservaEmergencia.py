# ═══════════════════════════════════════════
#  RESERVA DE EMERGÊNCIA
#  Calcula quanto foi investido em renda fixa
#  (CDB + Tesouro) e o progresso em relação
#  à meta de 6 meses de custo de vida.
# ═══════════════════════════════════════════
import pandas as pd
from Back_end.paineis.pessoal.services.calculos import custo_vida
from Back_end.data.tesouro_service import resumo_atual as _resumo_tesouro


KEYWORDS_TESOURO = ['aplicação - tesouro', 'aplicacao - tesouro', 'tesouro selic',
                    'tesouro ipca', 'tesouro prefixado']
KEYWORDS_CDB     = ['compra de cdb', 'aplicação - cdb', 'aplicacao - cdb']


def _col_descricao(df: pd.DataFrame) -> str:
    """Retorna o nome da coluna de descrição independente do encoding."""
    cols = [c for c in df.columns if 'escri' in c.lower()]
    return cols[0] if cols else 'Descrição'


def investido_tesouro(df: pd.DataFrame = None) -> float:
    """
    Valor líquido atual investido em Tesouro Direto,
    lido do extrato consolidado oficial (não mais estimado pelo CSV bancário).
    """
    resumo = _resumo_tesouro()
    return float(resumo.get("total_liquido", 0.0))


def investido_cdb(df: pd.DataFrame) -> float:
    """Soma total aplicado em CDB."""
    col  = _col_descricao(df)
    mask = df[col].str.lower().str.contains('|'.join(KEYWORDS_CDB), na=False)
    return float(df[mask & (df['Valor'] < 0)]['Valor'].abs().sum())


def reserva_emergencia(df: pd.DataFrame, meses: int = 6) -> dict:
    """
    Calcula o progresso da reserva de emergência.

    Retorna:
        total_tesouro   — quanto foi aplicado em Tesouro
        total_cdb       — quanto foi aplicado em CDB
        total_investido — soma dos dois
        meta            — custo_vida × meses
        progresso_pct   — % da meta atingida
        faltam          — valor que ainda falta investir
    """
    total_tesouro   = investido_tesouro(df)
    total_cdb       = investido_cdb(df)
    total_investido = round(total_tesouro + total_cdb, 2)

    custo_mensal    = custo_vida(df)
    meta            = round(custo_mensal * meses, 2)

    progresso_pct   = round((total_investido / meta) * 100, 1) if meta > 0 else 0
    faltam          = round(max(meta - total_investido, 0), 2)

    return {
        "total_tesouro":   round(total_tesouro, 2),
        "total_cdb":       round(total_cdb, 2),
        "total_investido": total_investido,
        "meta":            meta,
        "meses":           meses,
        "custo_mensal":    round(custo_mensal, 2),
        "progresso_pct":   min(progresso_pct, 100.0),
        "faltam":          faltam,
        "atingida":        bool(total_investido >= meta),
    }