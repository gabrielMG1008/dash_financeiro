// ═══════════════════════════════════════════
//  COMPONENT — CARTEIRA PIE (Investimentos)
// ═══════════════════════════════════════════
import { fetchCarteira } from '../services/investService.js';

// Nomes como aparecem no Extrato de Custódia (fonte do gráfico)
const CORES = {
  'Bolsa de Valores': '#00d4aa',
  'Renda Fixa':       '#3b82f6',
  'Tesouro Direto':   '#fbbf24',
  'FII':              '#00d4aa',
  'Ações':            '#3b82f6',
};

// Para tipos que ainda não estão no mapa acima (ex.: RDB, Fundos)
const CORES_EXTRA = ['#a78bfa', '#f472b6', '#fb923c', '#34d399', '#60a5fa'];

let chartCarteira = null;

export async function carregarCarteira() {
  try {
    const dados = await fetchCarteira();

    document.getElementById('carteira-loading').style.display = 'none';
    document.getElementById('carteira-wrap').style.display    = 'block';

    const labels = dados.map(d => d.categoria);
    const values = dados.map(d => d.total);
    let extra = 0;
    const colors = labels.map(l => CORES[l] ?? CORES_EXTRA[extra++ % CORES_EXTRA.length]);

    if (chartCarteira) chartCarteira.destroy();

    const ctx = document.getElementById('chartCarteira').getContext('2d');
    chartCarteira = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels,
        datasets: [{
          data: values,
          backgroundColor: colors.map(c => c + 'cc'),
          borderColor: colors,
          borderWidth: 2,
          hoverOffset: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: true,
            position: 'right',
            labels: { color: '#a1a1aa', font: { size: 11 }, padding: 16 }
          },
          tooltip: {
            backgroundColor: '#27272a',
            borderWidth: 1,
            titleColor: '#f4f4f5',
            bodyColor: '#a1a1aa',
            padding: 10,
            callbacks: {
              label: ctx => {
                const total = values.reduce((a, b) => a + b, 0);
                const pct   = total > 0 ? ((ctx.parsed / total) * 100).toFixed(1) : 0;
                return ` R$ ${Number(ctx.parsed).toLocaleString('pt-BR', { minimumFractionDigits: 2 })} (${pct}%)`;
              }
            }
          }
        }
      }
    });

  } catch (e) {
    document.getElementById('carteira-loading').innerHTML =
      `<div class="error-state">Erro ao carregar carteira: ${e.message}</div>`;
  }
}