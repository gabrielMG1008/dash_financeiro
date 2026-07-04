// ═══════════════════════════════════════════
//  COMPONENT — DIVIDENDOS CHART (Investimentos)
// ═══════════════════════════════════════════
import { fetchDividendos } from '../services/investService.js';

let chartDividendos = null;

export async function carregarDividendos() {
  try {
    const dados = await fetchDividendos();

    document.getElementById('dividendos-loading').style.display = 'none';
    document.getElementById('dividendos-wrap').style.display    = 'block';

    const labels = dados.map(d => d.mes_ref);
    const values = dados.map(d => d.dividendos);

    if (chartDividendos) chartDividendos.destroy();

    const ctx = document.getElementById('chartDividendos').getContext('2d');
    chartDividendos = new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Dividendos',
          data: values,
          backgroundColor: '#fbbf2444',
          borderColor: '#fbbf24',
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
              label: ctx => `Dividendos: R$ ${Number(ctx.parsed.y).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}`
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
    document.getElementById('dividendos-loading').innerHTML =
      `<div class="error-state">Erro ao carregar dividendos: ${e.message}</div>`;
  }
}