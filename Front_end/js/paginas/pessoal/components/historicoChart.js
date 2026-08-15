// ═══════════════════════════════════════════
//  COMPONENT — HISTÓRICO CHART
// ═══════════════════════════════════════════
import { fetchHistoricoDetalhado } from '../services/historicoService.js';
import { state } from '../../../state/dashboardState.js';
import { API } from '../../../config/api.js';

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

    // ── Busca projeção de gastos futuros com base nas faturas ──
    const mesAtual = labels[labels.length - 1] ?? new Date().toISOString().slice(0, 7);
    let projecao = [];
    try {
      const res = await fetch(`${API}/financeiro/fatura/projecao?mes=${mesAtual}`);
      projecao = await res.json();
    } catch (e) {
      console.warn('Não foi possível buscar projeção de fatura:', e);
    }

    // Estende os labels com os meses futuros da projeção
    const labelsComFuturo = [...labels];
    for (const p of projecao) {
      if (!labelsComFuturo.includes(p.mes_ref)) {
        labelsComFuturo.push(p.mes_ref);
      }
    }
    labelsComFuturo.sort();

    // Monta a linha de projeção alinhada aos labels completos
    // (null nos meses históricos, valor apenas nos meses futuros)
    const linhaProjecao = labelsComFuturo.map(mes => {
      const item = projecao.find(p => p.mes_ref === mes);
      return item ? item.total_gasto : null;
    });

    // Preenche ganhos/gastos reais com null nos meses futuros extras
    const ganhosComFuturo = labelsComFuturo.map((mes, i) => i < ganhos.length ? ganhos[i] : null);
    const gastosComFuturo = labelsComFuturo.map((mes, i) => i < gastos.length ? gastos[i] : null);

    if (state.chartHistorico) state.chartHistorico.destroy();

    const ctx = document.getElementById('chartHistorico').getContext('2d');
    state.chartHistorico = new Chart(ctx, {
      type: 'line',
      data: {
        labels: labelsComFuturo,
        datasets: [
          {
            label: 'Ganhos',
            data: ganhosComFuturo,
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
            data: gastosComFuturo,
            borderColor: '#f87171',
            backgroundColor: 'rgba(248,113,113,0.05)',
            borderWidth: 2,
            pointRadius: 3,
            pointBackgroundColor: '#f87171',
            fill: true,
            tension: 0.35
          },
          {
            label: 'Projeção (fatura futura)',
            data: linhaProjecao,
            borderColor: '#ef4444',
            borderWidth: 2,
            borderDash: [6, 4],
            pointRadius: 3,
            pointBackgroundColor: '#ef4444',
            fill: false,
            tension: 0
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
                const d     = dados[i];             // ← dados detalhados do mês (undefined em meses futuros)

                if (label === 'Ganhos' && d) {
                  const peso = valor > 0 ? d.maior_ganho_val / valor : 0;
                  return [
                    `Ganhos: ${fmtBRL(valor)}`,
                    `Maior ganho: ${fmtBRL(d.maior_ganho_val)} — ${d.maior_ganho_cat}`,
                    `Peso no mês: ${fmtPct(peso)}`
                  ];
                }

                if (label === 'Gastos' && d) {
                  const peso = valor > 0 ? d.maior_gasto_val / valor : 0;
                  return [
                    `Gastos: ${fmtBRL(valor)}`,
                    `Maior gasto: ${fmtBRL(d.maior_gasto_val)} — ${d.maior_gasto_cat}`,
                    `Peso no mês: ${fmtPct(peso)}`
                  ];
                }

                if (label === 'Projeção (fatura futura)') {
                  return `Projeção de gasto: ${fmtBRL(valor)}`;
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