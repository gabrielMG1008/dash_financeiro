// ═══════════════════════════════════════════
//  COMPONENT — BARRAS DE PROGRESSO (Metas)
//  Lado esquerdo: Global + Investimento + Negócios + Pessoal
// ═══════════════════════════════════════════
import { fetchResumoMetas } from '../services/metasServices.js';

const ICONES = {
  investimentos: '📈',
  negocios:      '🏪',
  pessoal:       '🪖',
};

const LABELS = {
  investimentos: 'Investimento',
  negocios:      'Negócios',
  pessoal:       'Pessoal',
};

export async function carregarBarrasProgresso() {
  const container = document.getElementById('metas-barras');
  if (!container) return;

  container.innerHTML = '<div class="loading"><span class="spinner"></span>carregando…</div>';

  try {
    const dados = await fetchResumoMetas();
    const { global_pct, progresso_por_painel } = dados;

    const barraHtml = (label, pct, icone) => `
      <div style="background:var(--bg-card2);border-radius:12px;padding:14px;margin-bottom:10px;">
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
          <span style="font-size:18px;">${icone}</span>
          <span style="font-size:12px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.05em;">${label}</span>
          <span style="margin-left:auto;font-size:14px;font-weight:600;color:var(--accent);">${pct}%</span>
        </div>
        <div style="background:var(--bg-card);border-radius:4px;height:6px;overflow:hidden;">
          <div style="width:${pct}%;height:100%;background:var(--accent);border-radius:4px;transition:width 0.8s ease;"></div>
        </div>
      </div>`;

    let html = barraHtml('Global', global_pct, '🌐');

    for (const [painel, pct] of Object.entries(progresso_por_painel)) {
      html += barraHtml(LABELS[painel] ?? painel, pct, ICONES[painel] ?? '📌');
    }

    container.innerHTML = html;

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}