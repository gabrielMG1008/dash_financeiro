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

  // ── Ganhos — histórico mensal ──
  if (tipo === 'ganhos') {
    titulo.innerText = 'Gráfico de Ganhos';
    const dados  = await fetchHistorico();
    const labels = dados.map(d => d.mes_ref);
    const valores = dados.map(d => d.ganhos);

    state.graficoAtual = new Chart(canvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Ganhos',
          data: valores,
          backgroundColor: '#22c55e99',
          borderColor: '#22c55e',
          borderWidth: 1,
          borderRadius: 4
        }]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: tooltipComum }, scales: scalesComuns }
    });
  }

  // ── Gastos — histórico mensal ──
  if (tipo === 'gastos') {
    titulo.innerText = 'Gráfico de Gastos';
    const dados   = await fetchHistorico();
    const labels  = dados.map(d => d.mes_ref);
    const valores = dados.map(d => d.gastos);

    state.graficoAtual = new Chart(canvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Gastos',
          data: valores,
          backgroundColor: '#ef444499',
          borderColor: '#ef4444',
          borderWidth: 1,
          borderRadius: 4
        }]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: tooltipComum }, scales: scalesComuns }
    });
  }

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

  if (state.graficoAtual) {
    state.graficoAtual.destroy();
    state.graficoAtual = null;
  }
}