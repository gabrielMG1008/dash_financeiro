// ═══════════════════════════════════════════
//  COMPONENT — BOLA DE NEVE MODAL
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

const fmtBRL = v => 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

let dadosBolaDeNeve = null;

async function fetchBolaDeNeve() {
  if (dadosBolaDeNeve) return dadosBolaDeNeve;
  const res = await fetch(`${API}/investimentos/bola-de-neve`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  dadosBolaDeNeve = await res.json();
  return dadosBolaDeNeve;
}

// ── Aside: mostra o ativo mais próximo ───────────────────
export async function carregarBolaDeNeveAside() {
  const container = document.getElementById('bola-neve-aside');
  if (!container) return;

  try {
    const dados = await fetchBolaDeNeve();
    if (!dados.length) { container.innerHTML = '—'; return; }

    const top = dados.find(d => !d.aviso);
    if (!top) { container.innerHTML = '—'; return; }
    const pct = top.progresso_pct;
    const cor = pct >= 75 ? 'var(--positive)' : pct >= 40 ? 'var(--accent)' : 'var(--warn)';

    container.innerHTML = `
      <div style="font-size:11px;color:var(--text-muted);margin-bottom:4px;">
        ${top.ticker}
        <span style="float:right;color:${cor};font-weight:600;">${pct}%</span>
      </div>
      <div style="background:var(--bg-card2);border-radius:4px;height:5px;overflow:hidden;">
        <div style="width:${pct}%;height:100%;background:${cor};border-radius:4px;transition:width 0.8s ease;"></div>
      </div>
      <div style="font-size:10px;color:var(--text-dim);margin-top:4px;">
        faltam ${top.faltam_cotas} cotas · ${fmtBRL(top.faltam_reais)}
      </div>`;
  } catch (e) {
    container.innerHTML = `<span style="color:var(--negative);font-size:10px;">erro</span>`;
  }
}

// ── Modal: tabela completa de bola de neve ───────────────
// ═══════════════════════════════════════════
//  SUBSTITUA a função abrirModalBolaDeNeve() inteira
//  pelo código abaixo, para exibir os níveis
//  (0.1x → 1x → 10x → 100x → 1000x → 10000x)
// ═══════════════════════════════════════════

export async function abrirModalBolaDeNeve() {
  const containerAnterior = document.getElementById('invest-modal-conteudo');
  if (containerAnterior) containerAnterior.remove();

  const modal  = document.getElementById('graficoModal');
  const titulo = document.getElementById('graficoTitulo');
  const canvas = document.getElementById('graficoCanvas');

  titulo.innerText     = 'Bola de neve — Progresso de autofinanciamento';
  canvas.style.display = 'none';

  let tabela = document.getElementById('bola-neve-tabela');
  if (!tabela) {
    tabela = document.createElement('div');
    tabela.id = 'bola-neve-tabela';
    canvas.parentNode.insertBefore(tabela, canvas.nextSibling);
  }

  tabela.innerHTML = '<div class="loading"><span class="spinner"></span>calculando…</div>';
  modal.style.display = 'flex';
  modal.onclick = (e) => { if (e.target === modal) fecharModalBolaDeNeve(); };

  try {
    const dados = await fetchBolaDeNeve();

    // ═══════════════════════════════════════════
//  SUBSTITUA o bloco "const linhas = dados.map(d => { ... })"
//  por este, dentro de abrirModalBolaDeNeve()
// ═══════════════════════════════════════════

    const linhas = dados.map(d => {
      // Ativo sem cotação ou ainda sem provento: linha informativa
      if (d.aviso) {
        return `
        <tr>
          <td style="padding:10px 8px;white-space:nowrap;"><strong style="color:var(--accent)">${d.ticker}</strong></td>
          <td style="padding:10px 8px;">${d.preco != null ? fmtBRL(d.preco) : '—'}</td>
          <td style="padding:10px 8px;color:var(--warn)">—</td>
          <td style="padding:10px 8px;">${d.cotas_atuais}</td>
          <td colspan="4" style="padding:10px 8px;color:var(--text-dim);font-size:11px;">${d.aviso}</td>
        </tr>`;
      }

      const pct = d.progresso_pct;
      const cor = pct >= 75 ? 'var(--positive)' : pct >= 40 ? 'var(--accent)' : 'var(--warn)';

      // Badge fica ao lado do ticker, sem empurrar layout (posição fixa)
      const nivelBadge = d.nivel_atual !== '0.1x'
        ? `<span style="display:inline-block;background:var(--accent2);color:#fff;font-size:9px;padding:2px 5px;border-radius:4px;margin-left:4px;white-space:nowrap;">✓${d.nivel_atual}</span>`
        : '';

      const metaLabel = d.nivel_maximo
        ? `🏆 Máximo`
        : `Meta ${d.nivel_proximo}`;

      return `
        <tr>
          <td style="padding:10px 8px;white-space:nowrap;">
            <strong style="color:var(--accent)">${d.ticker}</strong>${nivelBadge}
          </td>
          <td style="padding:10px 8px;">${fmtBRL(d.preco)}</td>
          <td style="padding:10px 8px;color:var(--warn)">R$ ${Number(d.div_por_cota).toFixed(4)}</td>
          <td style="padding:10px 8px;">${d.cotas_atuais}</td>
          <td style="padding:10px 8px;">${d.cotas_necessarias}</td>
          <td style="padding:10px 8px;">
            <div style="display:flex;align-items:center;gap:6px;">
              <div style="flex:1;min-width:0;background:var(--bg-card2);border-radius:4px;height:6px;overflow:hidden;">
                <div style="width:${pct}%;height:100%;background:${cor};border-radius:4px;"></div>
              </div>
              <span style="color:${cor};font-size:11px;font-weight:600;min-width:34px;text-align:right;flex-shrink:0;">${pct}%</span>
            </div>
            <div style="font-size:9px;color:var(--text-dim);margin-top:3px;">${metaLabel}</div>
          </td>
          <td style="padding:10px 8px;color:var(--text-muted);white-space:nowrap;">${d.faltam_cotas} cotas</td>
          <td style="padding:10px 8px;color:var(--negative);white-space:nowrap;">${fmtBRL(d.faltam_reais)}</td>
        </tr>`;
    }).join('');

    tabela.innerHTML = `
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:12px;color:var(--text);table-layout:fixed;">
          <colgroup>
            <col style="width:16%;">
            <col style="width:10%;">
            <col style="width:10%;">
            <col style="width:10%;">
            <col style="width:14%;">
            <col style="width:22%;">
            <col style="width:9%;">
            <col style="width:9%;">
          </colgroup>
          <thead>
            <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;border-bottom:1px solid var(--border);">
              <th style="padding:10px 8px;text-align:left;">Ativo</th>
              <th style="padding:10px 8px;text-align:left;">Preço cota</th>
              <th style="padding:10px 8px;text-align:left;">Div/cota</th>
              <th style="padding:10px 8px;text-align:left;">Cotas atuais</th>
              <th style="padding:10px 8px;text-align:left;">Cotas p/ próx. nível</th>
              <th style="padding:10px 8px;text-align:left;">Progresso</th>
              <th style="padding:10px 8px;text-align:left;">Faltam</th>
              <th style="padding:10px 8px;text-align:left;">Valor faltante</th>
            </tr>
          </thead>
          <tbody>${linhas}</tbody>
        </table>
        <div style="margin-top:12px;padding:10px;background:var(--bg-card2);border-radius:8px;font-size:11px;color:var(--text-muted);">
          💡 <strong style="color:var(--text);">Como funciona:</strong>
          Ao atingir a meta de autofinanciar 1 cota/mês (nível 1x), a meta sobe automaticamente
          para 10x, depois 100x, 1000x e 10000x — cada nível multiplica a meta anterior por 10.
        </div>
      </div>`;

  } catch (e) {
    tabela.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Fecha modal ──────────────────────────────────────────
export function fecharModalBolaDeNeve() {
  const modal     = document.getElementById('graficoModal');
  const canvas    = document.getElementById('graficoCanvas');
  const tabela    = document.getElementById('bola-neve-tabela');
  const container = document.getElementById('invest-modal-conteudo');

  modal.style.display  = 'none';
  canvas.style.display = 'block';
  if (tabela)    tabela.remove();
  if (container) container.remove();
  dadosBolaDeNeve = null;
}