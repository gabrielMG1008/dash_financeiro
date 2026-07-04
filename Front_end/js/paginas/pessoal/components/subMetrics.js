// ═══════════════════════════════════════════
//  COMPONENT — SUB METRICS (meta de gasto)
// ═══════════════════════════════════════════
import { fmtMoney } from '../../../utils/formatters.js';
import { state } from '../../../state/dashboardState.js';

/** Atualiza a barra e texto de meta de gasto. */
export function atualizarMetaGasto() {
  const gastoAtual = state.dadosResumo.gastos_mes ?? 0;
  const metaGasto  = state.dadosResumo.meta_gasto  ?? 0;

  const aderencia = metaGasto > 0 ? gastoAtual / metaGasto : 0;
  const pct       = Math.min(aderencia * 100, 100).toFixed(0);

  // Emoji de status conforme o quanto do limite foi usado
  const emoji = aderencia <= 0.6
    ? '📈'   // muito abaixo da meta
    : aderencia <= 0.8
      ? '😎'  // confortável
      : aderencia <= 1
        ? '🧐' // próximo do limite
        : '🚨'; // estourou a meta

  document.getElementById('meta-gasto-val').textContent =
    `${fmtMoney(gastoAtual)} ${emoji} ${fmtMoney(metaGasto)}`;

  const bar = document.getElementById('meta-bar');
  if (bar) {
    bar.style.width = pct + '%';
    bar.style.background =
      aderencia <= 0.8
        ? 'var(--positive)'
        : aderencia <= 1
          ? 'var(--accent)'
          : 'var(--negative)';
  }
}