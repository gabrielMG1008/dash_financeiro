// ═══════════════════════════════════════════
//  COMPONENT — HISTÓRICO CHART
// ═══════════════════════════════════════════
import { fetchHistoricoDetalhado } from '../services/historicoService.js';
import { state } from '../../../state/dashboardState.js';

const fmtBRL = v => 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtPct = v => (Number(v) * 100).toFixed(1) + '%';

export async function carregarHistorico() {
  try {
    const dados = await fetchHistoricoDetalhado();

    document.getElementById('historico-loading').style.display = 'none';

    const wrap = document.getElementById('historico-wrap');
    wrap.style.display = 'block';
    wrap.classList.add('fade-in');

    const labels      = dados.map(d => d.mes_ref);
    const ganhos      = dados.map(d => d.ganhos);
    const gastos      = dados.map(d => d.gastos);
    const totalGanhos = ganhos.reduce((a, b) => a + b, 0);
    const totalGastos = gastos.reduce((a, b) => a + b, 0);

    if (state.chartHistorico) state.chartHistorico.destroy();

    const ctx = document.getElementById('chartHistorico').getContext('2d');
    state.chartHistorico = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Ganhos',
            data: ganhos,
            borderColor: '#00d4aa',
            backgroundColor: 'rgba(0,212,170,0.07)',
            borderWidth: 2,
            pointRadius: 3,
            pointBackgroundColor: '#00d4aa',
            fill: true,
            tension: 0.35
          },
          {
            label: 'Gastos',
            data: gastos,
            borderColor: '#f87171',
            backgroundColor: 'rgba(248,113,113,0.05)',
            borderWidth: 2,
            pointRadius: 3,
            pointBackgroundColor: '#f87171',
            fill: true,
            tension: 0.35
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#27272a',
            borderColor: '#3f3f46',
            borderWidth: 1,
            titleColor: '#f4f4f5',
            bodyColor: '#a1a1aa',
            padding: 12,
            callbacks: {
              title(ctx) {
                return ctx[0]?.label ?? '';
              },
              label(ctx) {
                const i     = ctx.dataIndex;        // ← índice do mês
                const label = ctx.dataset.label;
                const valor = ctx.parsed.y;
                const d     = dados[i];             // ← dados detalhados do mês

                if (label === 'Ganhos') {
                  const peso = valor > 0 ? d.maior_ganho_val / valor : 0;
                  return [
                    `Ganhos: ${fmtBRL(valor)}`,
                    `Maior ganho: ${fmtBRL(d.maior_ganho_val)} — ${d.maior_ganho_cat}`,
                    `Peso no mês: ${fmtPct(peso)}`
                  ];
                }

                if (label === 'Gastos') {
                  const peso = valor > 0 ? d.maior_gasto_val / valor : 0;
                  return [
                    `Gastos: ${fmtBRL(valor)}`,
                    `Maior gasto: ${fmtBRL(d.maior_gasto_val)} — ${d.maior_gasto_cat}`,
                    `Peso no mês: ${fmtPct(peso)}`
                  ];
                }

                return `${label}: ${fmtBRL(valor)}`;
              }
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
              color: '#71717a',
              font:  { size: 10 },
              callback: v => 'R$' + Number(v).toLocaleString('pt-BR')
            },
            grid: { color: 'rgba(255,255,255,0.06)' }
          }
        }
      }
    });

  } catch (e) {
    document.getElementById('historico-loading').innerHTML =
      `<div class="error-state">Erro ao carregar histórico: ${e.message}</div>`;
  }
}