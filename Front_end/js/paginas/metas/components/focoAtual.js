// ═══════════════════════════════════════════
//  COMPONENT — FOCO ATUAL (Metas)
//  Lado direito: objetivo em foco + botões olho
// ═══════════════════════════════════════════
import { fetchResumoMetas } from '../services/metasServices.js';

export async function carregarFocoAtual() {
  const container = document.getElementById('metas-foco');
  if (!container) return;

  try {
    const dados = await fetchResumoMetas();
    const foco  = dados.em_foco;

    container.innerHTML = `
      <div style="border:1px solid var(--border);border-radius:16px;padding:16px;text-align:center;margin-bottom:16px;">
        <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">
          Objetivo com maior foco
        </div>
        <div style="font-size:16px;font-weight:600;color:var(--text);">
          ${foco ? foco.nome : 'Nenhum objetivo em foco'}
        </div>
        ${foco ? `<div style="font-size:11px;color:var(--accent);margin-top:4px;">${foco.sem_valor ? 'ainda não concluído' : foco.progresso_pct + '% concluído'}</div>` : ''}
      </div>

      <div style="display:flex;flex-direction:column;gap:10px;">
        ${botaoPainel('investimentos', 'Investimento')}
        ${botaoPainel('negocios', 'Negócios')}
        ${botaoPainel('pessoal', 'Pessoal')}
      </div>`;

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

function botaoPainel(painel, label) {
  return `
    <button
      onclick="window.abrirModalObjetivos('${painel}')"
      class="right-btn"
      style="display:flex;align-items:center;gap:10px;justify-content:flex-start;">
      <span style="font-size:16px;">🚩</span>
      <span>focado em: <strong>${label}</strong></span>
    </button>`;
}