// ═══════════════════════════════════════════
//  COMPONENT — RESUMO CARDS
// ═══════════════════════════════════════════
import { fmt, fmtPct } from '../../../utils/formatters.js';
import { setVariation, stopSpinner, showStatus } from '../../../utils/dom.js';
import { fetchResumo } from '../services/resumoService.js';
import { state } from '../../../state/dashboardState.js';
import { atualizarMetaGasto } from './subMetrics.js';

export async function carregarResumo() {
  const mes = document.getElementById('mes-input').value;
  showStatus('buscando…');

  try {
    const d = await fetchResumo(mes);
    state.dadosResumo = d;

    // — Valores principais —
    document.getElementById('ganhos-mes').textContent  = fmt(d.ganhos_mes);
    document.getElementById('gastos-mes').textContent  = fmt(d.gastos_mes);
    document.getElementById('saldo-atual').textContent = fmt(d.saldo_atual);
    document.getElementById('custo-vida').textContent  = fmt(d.custo_vida);

    stopSpinner('spin-ganhos');
    stopSpinner('spin-gastos');
    stopSpinner('spin-saldo');

    // — Variação ganhos: diferença + percentual —
    if (d.variacao_ganhos != null) {
      setVariation('var-ganhos', d.variacao_ganhos, d.variacao_percentual_ganhos, true);
    }

    // — Variação gastos: diferença + percentual —
    if (d.variacao_gastos != null) {
      setVariation('var-gastos', d.variacao_gastos, d.variacao_percentual_gastos, false);
    }

    // — Variação saldo: só diferença absoluta —
    if (d.variacao_saldo != null) {
      setVariation('var-saldo', d.variacao_saldo, null, true);
    }

    // — Sub-métricas —
    document.getElementById('taxa-economica').textContent =
      d.taxa_economia != null ? fmtPct(d.taxa_economia) : '—';

    document.getElementById('taxa-gasto').textContent =
      d.taxa_gasto != null ? fmtPct(d.taxa_gasto) : '—';

    document.getElementById('fluxo-liquido').textContent = fmt(d.fluxo_liquido);

    atualizarMetaGasto();

    showStatus('atualizado', 'var(--positive)');
    setTimeout(() => showStatus(''), 3000);

  } catch (e) {
    showStatus('erro: ' + e.message, 'var(--negative)');
    ['ganhos-mes','gastos-mes','saldo-atual','custo-vida',
     'taxa-economica','taxa-gasto','fluxo-liquido'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = 'erro';
    });
    ['spin-ganhos','spin-gastos','spin-saldo'].forEach(stopSpinner);
  }
}