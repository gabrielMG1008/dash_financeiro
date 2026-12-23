// ═══════════════════════════════════════════
//  COMPONENT — MODAIS DE INVESTIMENTO
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';
import { fetchHistoricoMensal, fetchDividendosIdentificados } from '../services/investService.js';
import { fetchReserva } from './reservaEmergencia.js';

const fmtBRL = v => 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function abrirModal(titulo, conteudo) {
  // Limpa elementos de modais anteriores
  const tabelaAnterior = document.getElementById('bola-neve-tabela');
  if (tabelaAnterior) tabelaAnterior.remove();

  const modal    = document.getElementById('graficoModal');
  const tituloEl = document.getElementById('graficoTitulo');
  const canvas   = document.getElementById('graficoCanvas');

  tituloEl.innerText   = titulo;
  canvas.style.display = 'none';

  // Sempre um container novo: uma busca antiga (de outro modal) não
  // consegue mais escrever por cima do modal aberto agora.
  document.getElementById('invest-modal-conteudo')?.remove();
  const container = document.createElement('div');
  container.id = 'invest-modal-conteudo';
  container.style.cssText = 'max-height:520px;overflow-y:auto;padding:4px;';
  canvas.parentNode.insertBefore(container, canvas.nextSibling);

  container.innerHTML = conteudo;
  modal.style.display = 'flex';
  modal.onclick = (e) => { if (e.target === modal) fecharInvestModal(); };
  return container;
}

// Busca JSON e falha com mensagem clara se o backend devolver erro
async function getJSON(url) {
  const r = await fetch(url);
  const dados = await r.json().catch(() => null);
  if (!r.ok || dados == null) throw new Error(dados?.erro || `HTTP ${r.status}`);
  if (dados.erro) throw new Error(dados.erro);
  return dados;
}

export function fecharInvestModal() {
  const modal     = document.getElementById('graficoModal');
  const canvas    = document.getElementById('graficoCanvas');
  const container = document.getElementById('invest-modal-conteudo');
  const tabela    = document.getElementById('bola-neve-tabela');

  modal.style.display  = 'none';
  canvas.style.display = 'block';
  if (container) container.remove();
  if (tabela)    tabela.remove();
}

// ── Modal: Histórico de aportes — gráfico de barras ──────
export async function abrirModalAportes() {
  const container = abrirModal('Histórico de aportes', `
    <div style="position:relative;height:400px;">
      <canvas id="chartAportesModal"></canvas>
    </div>
    <div id="total-aportes" style="margin-top:10px;padding:10px;background:var(--bg-card2);border-radius:8px;font-size:12px;color:var(--text-muted);">
      calculando…
    </div>`);

  try {
    const dados  = await fetchHistoricoMensal();
    if (!container.isConnected) return;   // modal fechado durante o carregamento
    const labels = dados.map(d => d.mes_ref);
    const values = dados.map(d => d.gastos);
    const total  = values.reduce((a, b) => a + b, 0);

    new Chart(document.getElementById('chartAportesModal').getContext('2d'), {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Aportes',
          data: values,
          backgroundColor: '#00d4aa44',
          borderColor: '#00d4aa',
          borderWidth: 1,
          borderRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#27272a',
            borderWidth: 1,
            titleColor: '#f4f4f5',
            bodyColor: '#a1a1aa',
            padding: 10,
            callbacks: {
              label: ctx => `Aporte: R$ ${Number(ctx.parsed.y).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`
            }
          }
        },
        scales: {
          x: { ticks: { color: '#71717a', font: { size: 10 }, maxRotation: 45 }, grid: { color: 'rgba(255,255,255,0.06)' } },
          y: { ticks: { color: '#71717a', font: { size: 10 }, callback: v => 'R$' + Number(v).toLocaleString('pt-BR') }, grid: { color: 'rgba(255,255,255,0.06)' } }
        }
      }
    });

    document.getElementById('total-aportes').innerHTML =
      `Total aportado: <strong style="color:var(--accent);">R$ ${total.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</strong>`;

  } catch (e) {
    if (container.isConnected) container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Modal: Proventos recebidos — tabela (extrato da B3) ──
export async function abrirModalDividendos() {
  const container = abrirModal('Proventos recebidos', '<div class="loading"><span class="spinner"></span>carregando…</div>');

  try {
    const dados = await fetchDividendosIdentificados();
    if (!container.isConnected) return;   // modal fechado durante o carregamento
    const total = dados.reduce((a, b) => a + b.valor_recebido, 0);

    const linhas = dados.map(d => `
      <tr>
        <td style="padding:8px;"><strong style="color:var(--accent)">${d.ticker}</strong></td>
        <td style="padding:8px;color:var(--text-muted)">${d.data_credito}</td>
        <td style="padding:8px;color:var(--text-muted);font-size:11px;">${d.tipo_evento}</td>
        <td style="padding:8px;color:var(--positive)">${fmtBRL(d.valor_recebido)}</td>
      </tr>`).join('');

    container.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;color:var(--text);">
        <thead>
          <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;border-bottom:1px solid var(--border);">
            <th style="padding:8px;text-align:left;">Ativo</th>
            <th style="padding:8px;text-align:left;">Pagamento</th>
            <th style="padding:8px;text-align:left;">Tipo</th>
            <th style="padding:8px;text-align:left;">Recebido</th>
          </tr>
        </thead>
        <tbody>${linhas}</tbody>
        <tfoot>
          <tr style="border-top:1px solid var(--border);">
            <td colspan="3" style="padding:8px;color:var(--text-muted);font-size:11px;">Total recebido</td>
            <td style="padding:8px;color:var(--accent);font-weight:600;">${fmtBRL(total)}</td>
          </tr>
        </tfoot>
      </table>`;
  } catch (e) {
    if (container.isConnected) container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Modal: Reserva de emergência ─────────────────────────
export async function abrirModalReserva() {
  const container = abrirModal('Reserva de emergência', '<div class="loading"><span class="spinner"></span>calculando…</div>');

  try {
    const d   = await fetchReserva();
    if (!container.isConnected) return;   // modal fechado durante o carregamento
    const pct = d.progresso_pct;
    const cor = pct >= 100 ? 'var(--positive)' : pct >= 60 ? 'var(--accent)' : 'var(--warn)';

    container.innerHTML = `
      <div style="padding:8px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;">
          <span style="font-size:22px;font-family:'DM Mono',monospace;color:var(--text);">R$ ${Number(d.total_investido).toLocaleString('pt-BR',{minimumFractionDigits:2})}</span>
          <span style="font-size:14px;color:${cor};font-weight:600;">${pct}%</span>
        </div>
        <div style="background:var(--bg-card2);border-radius:4px;height:8px;overflow:hidden;margin-bottom:12px;">
          <div style="width:${pct}%;height:100%;background:${cor};border-radius:4px;transition:width 0.8s ease;"></div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:12px;">
          <div style="background:var(--bg-card2);border-radius:8px;padding:10px;">
            <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;margin-bottom:4px;">CDB</div>
            <div style="font-size:14px;color:var(--accent);">${fmtBRL(d.total_cdb)}</div>
          </div>
          <div style="background:var(--bg-card2);border-radius:8px;padding:10px;">
            <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;margin-bottom:4px;">Tesouro</div>
            <div style="font-size:14px;color:var(--accent);">${fmtBRL(d.total_tesouro)}</div>
          </div>
          <div style="background:var(--bg-card2);border-radius:8px;padding:10px;">
            <div style="font-size:10px;color:var(--text-dim);text-transform:uppercase;margin-bottom:4px;">Meta</div>
            <div style="font-size:14px;color:var(--text);">${fmtBRL(d.meta)}</div>
          </div>
        </div>
        <div style="padding:10px;background:var(--bg-card2);border-radius:8px;font-size:12px;color:var(--text-muted);">
          Meta = ${d.meses} meses × custo mensal de ${fmtBRL(d.custo_mensal)}<br>
          ${d.atingida
            ? '<span style="color:var(--positive);">✔ Reserva de emergência atingida!</span>'
            : `Faltam <strong style="color:var(--warn);">${fmtBRL(d.faltam)}</strong> para completar.`}
        </div>
      </div>`;
  } catch (e) {
    if (container.isConnected) container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ═══════════════════════════════════════════
//  Adicione este bloco no final do seu
//  investModais.js (depois de abrirModalReserva)
// ═══════════════════════════════════════════

// ── Modal: Desempenho (XIRR / TWR) por ativo ─────────────
export async function abrirModalDesempenho() {
  const container = abrirModal('Desempenho dos investimentos', '<div class="loading"><span class="spinner"></span>calculando…</div>');

  try {
    const [desemp, carteira] = await Promise.all([
      getJSON(`${API}/investimentos/desempenho`),
      getJSON(`${API}/investimentos/carteira/detalhada`)
    ]);
    if (!container.isConnected) return;   // modal fechado durante o carregamento

    const totalAlocado = carteira.reduce((acc, c) => acc + (c.valor_atual || 0), 0);

    const linhas = desemp.map(d => {
      const xirrCor = d.xirr_pct != null
        ? (d.xirr_pct >= 0 ? 'var(--positive)' : 'var(--negative)')
        : 'var(--text-dim)';
      const twrCor = d.twr_pct != null
        ? (d.twr_pct >= 0 ? 'var(--positive)' : 'var(--negative)')
        : 'var(--text-dim)';

      return `
        <tr>
          <td style="padding:10px 8px;"><strong style="color:var(--accent)">${d.ticker}</strong></td>
          <td style="padding:10px 8px;color:${xirrCor};font-weight:600;">
            ${d.xirr_pct != null ? d.xirr_pct.toFixed(2) + '%' : '—'}
          </td>
          <td style="padding:10px 8px;color:${twrCor};font-weight:600;">
            ${d.twr_pct != null ? d.twr_pct.toFixed(2) + '%' : '—'}
          </td>
          <td style="padding:10px 8px;color:var(--text-muted);">
            ${d.twr_anualizado_pct != null ? d.twr_anualizado_pct.toFixed(2) + '%' : '—'}
          </td>
        </tr>`;
    }).join('');

    container.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;color:var(--text);">
        <thead>
          <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;border-bottom:1px solid var(--border);">
            <th style="padding:10px 8px;text-align:left;">Ativo</th>
            <th style="padding:10px 8px;text-align:left;">XIRR</th>
            <th style="padding:10px 8px;text-align:left;">TWR total</th>
            <th style="padding:10px 8px;text-align:left;">TWR anualizado</th>
          </tr>
        </thead>
        <tbody>
          ${linhas || '<tr><td colspan="4" style="padding:16px;text-align:center;color:var(--text-dim);">Nenhum dado disponível ainda.</td></tr>'}
        </tbody>
      </table>

      <div style="margin-top:14px;padding:12px 14px;background:var(--bg-card2);border-radius:8px;display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.05em;">Valor total alocado</span>
        <span style="font-size:18px;font-family:'DM Mono',monospace;color:var(--accent);font-weight:600;">${fmtBRL(totalAlocado)}</span>
      </div>

      <div style="margin-top:10px;padding:10px;background:var(--bg-card2);border-radius:8px;font-size:11px;color:var(--text-muted);">
        💡 <strong style="color:var(--text);">XIRR</strong> mostra a rentabilidade efetiva da sua carteira, considerando
        quando você aportou, os proventos recebidos e o patrimônio atual.
        <strong style="color:var(--text);">TWR</strong> mostra o desempenho do ativo independentemente de quanto ou quando
        você aportou, já incluindo os proventos — útil para comparar a qualidade de cada investimento isoladamente.
      </div>`;

  } catch (e) {
    if (container.isConnected) container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}