// ═══════════════════════════════════════════
//  COMPONENT — ACUMULADO CHART
// ═══════════════════════════════════════════
import { fetchAcumulado } from '../services/acumuladoService.js';
import { state } from '../../../state/dashboardState.js';

export async function carregarAcumulado() {
  try {
    const dados = await fetchAcumulado();

    document.getElementById('acumulado-loading').style.display = 'none';

    const wrap = document.getElementById('acumulado-wrap');
    wrap.style.display = 'block';
    wrap.classList.add('fade-in');

    const labels = dados.map(d => d.mes_ref);
    const ganhos = dados.map(d => d.ganhos_acumulados);
    const gastos = dados.map(d => d.gastos_acumulados);

    if (state.chartAcumulado) state.chartAcumulado.destroy();

    const ctx = document.getElementById('chartAcumulado').getContext('2d');
    state.chartAcumulado = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Ganhos acumulados',
            data: ganhos,
            borderColor: 'rgba(34, 255, 4, 0.81)',
            backgroundColor: 'rgba(34, 255, 4, 0.08)',
            borderWidth: 2,
            pointRadius: 0,
            fill: false,
            tension: 0.45,
            cubicInterpolationMode: 'monotone'
          },
          {
            label: 'Gastos acumulados',
            data: gastos,
            borderColor: 'rgba(253, 0, 0, 0.73)',
            backgroundColor: 'rgba(253, 0, 0, 0.05)',
            borderWidth: 2,
            pointRadius: 0,
            fill: false,
            tension: 0.45,
            cubicInterpolationMode: 'monotone'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        events: ['mousedown', 'mouseup', 'mousemove', 'wheel', 'touchstart', 'touchmove'],
        plugins: {
          zoom: {
            pan:  { enabled: true, mode: 'x', modifierKey: null },
            zoom: {
              wheel:  { enabled: true },
              pinch:  { enabled: true },
              mode: 'x'
            }
          },
          legend: { display: false },
          tooltip: {
            backgroundColor: '#27272a',
            borderWidth: 1,
            titleColor: '#f4f4f550',
            bodyColor: '#a1a1aa',
            padding: 10
          }
        },
        scales: {
          x: {
            ticks: {
              color: '#71717a',
              font: { size: 10 },
              maxRotation: 45,
              autoSkip: true
              //maxTicksLimit: 12  // mostra todos os meses sem pular
            },
            grid: { display: false }
          },
          y: {
            ticks: {
              color: '#71717a',
              font: { size: 10 },
              callback: v => 'R$' + Number(v).toLocaleString('pt-BR')
            },
            grid: { color: 'rgba(255,255,255,0.04)' }
          }
        }
      }
    })
  }catch (error) {
    console.error('Erro ao carregar gráfico acumulado:', error);
  }
}