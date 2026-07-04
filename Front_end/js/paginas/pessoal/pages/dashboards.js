// ═══════════════════════════════════════════
//  PAGE — DASHBOARDS (análise financeira)
// ═══════════════════════════════════════════
import { fmt } from '../../../utils/formatters.js';
import { fetchAnalise } from '../services/analiseService.js';
import { state } from '../../../state/dashboardState.js';
import { atualizarMetaGasto } from '../components/subMetrics.js';

export async function carregarAnalise() {
  try {
    const d = await fetchAnalise();
    state.dadosAnalise = d;

    if (d.volatilidade != null)
      document.getElementById('volatilidade-val').textContent = fmt(d.volatilidade);

    if (d.reserva_seguranca != null)
      document.getElementById('reserva-val').textContent = fmt(d.reserva_seguranca);

    atualizarMetaGasto();

  } catch (e) {
    document.getElementById('volatilidade-val').textContent = 'erro';
    document.getElementById('reserva-val').textContent      = 'erro';
  }
}