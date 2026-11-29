// ═══════════════════════════════════════════
//  COMPONENT — MODAL GRÁFICO
// ═══════════════════════════════════════════
import { fetchHistorico } from '../services/historicoService.js';
import { fetchAcumulado } from '../services/acumuladoService.js';
import { state } from '../../../state/dashboardState.js';
import { API } from '../../../config/api.js';

export async function mostrarGrafico(tipo) {
  const modal  = document.getElementById('graficoModal');
  const titulo = document.getElementById('graficoTitulo');
  const canvas = document.getElementById('graficoCanvas');

  limparRelatorio();
  modal.style.display = 'flex';

  modal.onclick = (e) => {
    if (e.target === modal) fecharModal();
  };

  if (state.graficoAtual) {
    state.graficoAtual.destroy();
    state.graficoAtual = null;
  }

  // Opções comuns de escala e tooltip
  const scalesComuns = {
    x: {
      ticks: { color: '#71717a', font: { size: 10 }, maxRotation: 45, autoSkip: true /*,maxTicksLimit: 24*/},
      grid:  { color: 'rgba(255,255,255,0.06)' }
    },
    y: {
      ticks: {
        color: '#71717a', font: { size: 10 },
        callback: v => 'R$' + Number(v).toLocaleString('pt-BR')
      },
      grid: { color: 'rgba(255,255,255,0.06)' }
    }
  };

  const tooltipComum = {
    backgroundColor: '#27272a',
    borderWidth: 1,
    titleColor: '#f4f4f5',
    bodyColor: '#a1a1aa',
    padding: 10,
    callbacks: {
      label: ctx => ctx.dataset.label + ': R$' + Number(ctx.parsed.y).toLocaleString('pt-BR', { minimumFractionDigits: 2 })
    }
  };

  // ── Patrimônio — acumulado com barras + linha de tendência (IPCA) ──
  if (tipo === 'patrimonio') {
    titulo.innerText = 'Crescimento Patrimonial';
    const dados   = await fetchAcumulado();
    const labels  = dados.map(d => d.mes_ref);
    const valores = dados.map(d => d.saldo_acumulado);

    // Busca previsão real (regressão linear + IPCA) do backend
    let previsaoReal = [];
    try {
      const resTendencia = await fetch(`${API}/investimentos/tendencia`);
      const tendencia    = await resTendencia.json();
      previsaoReal = tendencia.previsao_real || [];
    } catch (e) {
      console.warn('Não foi possível buscar tendência:', e);
    }

    // Estende os labels com os meses futuros previstos
    const labelsComFuturo = [...labels];
    const ultimoMes = labels[labels.length - 1];
    if (previsaoReal.length && ultimoMes) {
      const [ano, mes] = ultimoMes.split('-').map(Number);
      for (let i = 1; i <= previsaoReal.length; i++) {
        const novoMes  = mes + i;
        const novoAno  = ano + Math.floor((novoMes - 1) / 12);
        const mesFinal = ((novoMes - 1) % 12) + 1;
        labelsComFuturo.push(`${novoAno}-${String(mesFinal).padStart(2, '0')}`);
      }
    }

    // Linha de tendência: histórico real + previsão real (com IPCA)
    const linhaTendencia = [...valores, ...previsaoReal];

    // Barras: só valores reais, sem barra no período futuro
    const barrasComGap = [...valores, ...previsaoReal.map(() => null)];

    state.graficoAtual = new Chart(canvas, {
      data: {
        labels: labelsComFuturo,
        datasets: [
          {
            type: 'bar',
            label: 'Saldo acumulado',
            data: barrasComGap,
            backgroundColor: '#e4c20433',
            borderColor: '#e4c204',
            borderWidth: 1,
            borderRadius: 4,
            order: 2
          },
          {
            type: 'line',
            label: 'Tendência (poder de compra c/ IPCA)',
            data: linhaTendencia,
            borderColor: '#ffffff99',
            borderWidth: 2,
            pointRadius: (ctx) => ctx.dataIndex >= valores.length ? 3 : 0,
            pointBackgroundColor: '#fbbf24',
            fill: false,
            tension: 0.4,
            order: 1,
            segment: {
              borderDash:  (ctx) => ctx.p0DataIndex >= valores.length - 1 ? [6, 4]    : undefined,
              borderColor: (ctx) => ctx.p0DataIndex >= valores.length - 1 ? '#fbbf24' : '#ffffff99',
            }
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: true,
            labels: { color: '#71717a', font: { size: 11 } }
          },
          tooltip: {
            backgroundColor: '#27272a',
            borderWidth: 1,
            titleColor: '#f4f4f5',
            bodyColor: '#a1a1aa',
            padding: 10,
            callbacks: {
              label: ctx => {
                const isFuturo = ctx.dataIndex >= valores.length;
                const prefixo  = isFuturo ? '(previsto) ' : '';
                return `${prefixo}${ctx.dataset.label}: R$ ${Number(ctx.parsed.y).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`;
              }
            }
          }
        },
        scales: scalesComuns
      }
    });
  }

  // ── Fatura — histórico mensal de gastos no cartão ──
  if (tipo === 'fatura') {
    titulo.innerText = 'Histórico de Faturas';

    let dadosFatura = [];
    try {
      const res = await fetch(`${API}/financeiro/fatura/historico`);
      dadosFatura = await res.json();
    } catch (e) {
      console.warn('Erro ao buscar fatura:', e);
    }

    const labelsFatura  = dadosFatura.map(d => d.mes_ref);
    const valoresFatura = dadosFatura.map(d => d.total_gasto);

    state.graficoAtual = new Chart(canvas, {
      type: 'line',
      data: {
        labels: labelsFatura,
        datasets: [{
          label: 'Gasto na fatura',
          data: valoresFatura,
          borderColor: '#f472b6',
          backgroundColor: 'rgba(244,114,182,0.08)',
          borderWidth: 2,
          pointRadius: 3,
          pointBackgroundColor: '#f472b6',
          fill: true,
          tension: 0.35
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: tooltipComum
        },
        scales: scalesComuns
      }
    });
  }
}

export function fecharModal() {
  const modal = document.getElementById('graficoModal');
  modal.style.display = 'none';
  limparRelatorio();

  if (state.graficoAtual) {
    state.graficoAtual.destroy();
    state.graficoAtual = null;
  }
}

// ═══════════════════════════════════════════
//  RELATÓRIO DE GANHOS / GASTOS
//  Tabela: descrição | categoria | valor | data
//  Filtro por período e ordenação por valor.
// ═══════════════════════════════════════════
const fmtBRL  = v => 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtData = iso => iso ? iso.split('-').reverse().join('/') : '';
const esc     = t => String(t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const estiloInput = 'background:var(--bg-card2);border:1px solid var(--border);border-radius:8px;padding:6px 10px;color:var(--text);font-size:12px;font-family:\'DM Mono\',monospace;';

function limparRelatorio() {
  const cont = document.getElementById('relatorio-conteudo');
  if (cont) cont.remove();
  const canvas = document.getElementById('graficoCanvas');
  if (canvas) canvas.style.display = 'block';
}

export async function mostrarRelatorio(tipo) {
  const modal  = document.getElementById('graficoModal');
  const titulo = document.getElementById('graficoTitulo');
  const canvas = document.getElementById('graficoCanvas');

  if (state.graficoAtual) {
    state.graficoAtual.destroy();
    state.graficoAtual = null;
  }
  limparRelatorio();

  const ehGanho = tipo === 'ganhos';
  const cor     = ehGanho ? 'var(--positive)' : 'var(--negative)';

  titulo.innerText     = ehGanho ? 'Relatório de ganhos' : 'Relatório de gastos';
  canvas.style.display = 'none';

  const cont = document.createElement('div');
  cont.id = 'relatorio-conteudo';
  cont.innerHTML = `
    <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
      <label style="font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.06em;">De</label>
      <input id="rel-inicio" type="date" style="${estiloInput}">
      <label style="font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.06em;">Até</label>
      <input id="rel-fim" type="date" style="${estiloInput}">
      <button id="rel-limpar" class="btn-atualizar" style="background:var(--bg-card2);color:var(--text-muted);border:1px solid var(--border);">Limpar</button>
    </div>
    <div id="rel-corpo" style="max-height:420px;overflow-y:auto;"></div>
    <div id="rel-total" style="margin-top:10px;padding:10px 12px;background:var(--bg-card2);border-radius:8px;font-size:12px;color:var(--text-muted);"></div>`;
  canvas.parentNode.insertBefore(cont, canvas.nextSibling);

  modal.style.display = 'flex';
  modal.onclick = (e) => { if (e.target === modal) fecharModal(); };

  const inpInicio = document.getElementById('rel-inicio');
  const inpFim    = document.getElementById('rel-fim');
  const corpo     = document.getElementById('rel-corpo');
  const total     = document.getElementById('rel-total');

  let itens    = [];
  let maiorPrimeiro = true; // ordenação por valor

  function desenhar() {
    const ordenados = [...itens].sort((a, b) => maiorPrimeiro ? b.valor - a.valor : a.valor - b.valor);
    const seta = maiorPrimeiro ? '▼' : '▲';

    const linhas = ordenados.map(d => `
      <tr style="border-bottom:1px solid var(--border);">
        <td style="padding:8px;">${esc(d.descricao)}<div style="font-size:10px;color:var(--text-dim);">${esc(d.categoria)}</div></td>
        <td style="padding:8px;color:${cor};font-family:'DM Mono',monospace;white-space:nowrap;">${fmtBRL(d.valor)}</td>
        <td style="padding:8px;color:var(--text-muted);white-space:nowrap;">${fmtData(d.data)}</td>
      </tr>`).join('');

    corpo.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;color:var(--text);">
        <thead>
          <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.06em;border-bottom:1px solid var(--border);position:sticky;top:0;background:#141414;">
            <th style="padding:8px;text-align:left;">${ehGanho ? 'Nome do ganho' : 'Nome do gasto'}</th>
            <th id="rel-th-valor" style="padding:8px;text-align:left;cursor:pointer;white-space:nowrap;" title="Clique para inverter a ordem">Valor ${seta}</th>
            <th style="padding:8px;text-align:left;">Data</th>
          </tr>
        </thead>
        <tbody>
          ${linhas || '<tr><td colspan="3" style="padding:16px;text-align:center;color:var(--text-dim);">Nenhum registro no período.</td></tr>'}
        </tbody>
      </table>`;

    document.getElementById('rel-th-valor').onclick = () => { maiorPrimeiro = !maiorPrimeiro; desenhar(); };
  }

  async function carregar() {
    corpo.innerHTML = '<div class="loading"><span class="spinner"></span>carregando…</div>';
    try {
      const params = new URLSearchParams({ tipo });
      if (inpInicio.value) params.set('inicio', inpInicio.value);
      if (inpFim.value)    params.set('fim',    inpFim.value);

      const res = await fetch(`${API}/financeiro/relatorio?${params}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const dados = await res.json();

      itens = dados.itens;
      desenhar();
      total.innerHTML = `${dados.quantidade} registro${dados.quantidade === 1 ? '' : 's'} · Total: <strong style="color:${cor};">${fmtBRL(dados.total)}</strong>`;
    } catch (e) {
      corpo.innerHTML = `<div class="error-state">Erro ao carregar relatório: ${esc(e.message)}</div>`;
      total.textContent = '';
    }
  }

  inpInicio.onchange = carregar;
  inpFim.onchange    = carregar;
  document.getElementById('rel-limpar').onclick = () => { inpInicio.value = ''; inpFim.value = ''; carregar(); };

  carregar();
}