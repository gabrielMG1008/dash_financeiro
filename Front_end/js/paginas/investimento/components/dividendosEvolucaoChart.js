// ═══════════════════════════════════════════
//  COMPONENT — DIVIDENDOS EVOLUÇÃO CHART
//  Uma linha por FII mostrando dividendos
//  recebidos mês a mês.
// ═══════════════════════════════════════════
import { fetchDividendosIdentificados } from '../services/investService.js';

const CORES = {
  'MXRF11': '#00d4aa',
  'ITSA4':  '#3b82f6',
  'GAME11': '#f87171',
  'VGIP11': '#fbbf24',
  'HGLG11': '#a78bfa',
  'XPML11': '#34d399',
};

const COR_PADRAO = ['#e879f9','#fb923c','#38bdf8','#4ade80','#f472b6','#facc15'];

let chartEvolucao = null;

export async function carregarDividendosEvolucao() {
  const container = document.getElementById('dividendos-evolucao-loading');
  const wrap      = document.getElementById('dividendos-evolucao-wrap');
  if (!wrap) return;

  try {
    const detalhes = await fetchDividendosIdentificados();
    const identificados = detalhes.filter(d => d.ticker !== '?' && d.valor_recebido > 0);

    if (!identificados.length) {
      if (container) container.innerHTML = '<div class="error-state">Nenhum dividendo identificado.</div>';
      return;
    }

    // Coleta todos os meses únicos ordenados
    const meses = [...new Set(
      identificados.map(d => d.data_credito.slice(0, 7))
    )].sort();

    // Coleta todos os tickers únicos
    const tickers = [...new Set(identificados.map(d => d.ticker))];

    // Monta série por ticker: { mes → valor }
    const seriesPorTicker = {};
    for (const t of tickers) {
      seriesPorTicker[t] = {};
      for (const m of meses) seriesPorTicker[t][m] = 0;
    }

    for (const d of identificados) {
      const mes = d.data_credito.slice(0, 7);
      seriesPorTicker[d.ticker][mes] = (seriesPorTicker[d.ticker][mes] || 0) + d.valor_recebido;
    }

    // Monta datasets
    let corIdx = 0;
    const datasets = tickers.map(ticker => {
      const cor = CORES[ticker] ?? COR_PADRAO[corIdx++ % COR_PADRAO.length];
      return {
        label:           ticker,
        data:            meses.map(m => seriesPorTicker[ticker][m] || null),
        borderColor:     cor,
        backgroundColor: cor + '22',
        borderWidth:     2,
        pointRadius:     4,
        pointBackgroundColor: cor,
        fill:            false,
        tension:         0.3,
        spanGaps:        true,
      };
    });

    if (container) container.style.display = 'none';
    wrap.style.display = 'block';
    wrap.classList.add('fade-in');

    if (chartEvolucao) chartEvolucao.destroy();

    const ctx = document.getElementById('chartDividendosEvolucao').getContext('2d');
    chartEvolucao = new Chart(ctx, {
      type: 'line',
      data: { labels: meses, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: true,
            labels: { color: '#a1a1aa', font: { size: 11 }, padding: 16 }
          },
          tooltip: {
            backgroundColor: '#27272a',
            borderColor: '#3f3f46',
            borderWidth: 1,
            titleColor: '#f4f4f5',
            bodyColor: '#a1a1aa',
            padding: 10,
            callbacks: {
              label: ctx => `${ctx.dataset.label}: R$ ${Number(ctx.parsed.y).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`
            }
          }
        },
        scales: {
          x: {
            ticks: { color: '#71717a', font: { size: 10 }, maxRotation: 45 },
            grid:  { color: 'rgba(255,255,255,0.06)' }
          },
          y: {
            ticks: {
              color: '#71717a', font: { size: 10 },
              callback: v => 'R$' + Number(v).toLocaleString('pt-BR')
            },
            grid: { color: 'rgba(255,255,255,0.06)' }
          }
        }
      }
    });

  } catch (e) {
    if (container) container.innerHTML =
      `<div class="error-state">Erro ao carregar evolução: ${e.message}</div>`;
  }
}