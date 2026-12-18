// ═══════════════════════════════════════════
//  COMPONENT — RESUMO CARDS (Investimentos)
// ═══════════════════════════════════════════
import { fmt, fmtPct } from '../../../utils/formatters.js';
import { fetchInvestResumo } from '../services/investService.js';

export async function carregarResumoInvest() {
  const mes = document.getElementById('mes-input-invest').value;

  try {
    const d = await fetchInvestResumo(mes);

    document.getElementById('invest-patrimonio').textContent  = fmt(d.patrimonio_total);
    const aplicadoEl = document.getElementById('invest-patrimonio-aplicado');
    if (aplicadoEl && d.patrimonio_aplicado != null) {
      const dif = d.patrimonio_total - d.patrimonio_aplicado;
      const cor = dif >= 0 ? 'var(--positive)' : 'var(--negative)';
      aplicadoEl.innerHTML = `aplicado ${fmt(d.patrimonio_aplicado)} · `
        + `<span style="color:${cor}">${dif >= 0 ? '+' : ''}${fmt(dif)}</span>`;
    }
    document.getElementById('invest-aporte-mes').textContent  = fmt(d.aportes_mes);
    document.getElementById('invest-dividendos-mes').textContent = fmt(d.dividendos_mes);
    document.getElementById('invest-dividendos-total').textContent = fmt(d.dividendos_total);
    document.getElementById('invest-rentabilidade').textContent = fmtPct(d.rentabilidade);
    document.getElementById('invest-aporte-medio').textContent = fmt(d.aporte_medio_mensal);

  } catch (e) {
    console.error('Erro ao carregar resumo de investimentos:', e.message);
  }
}