// ═══════════════════════════════════════════
//  UTILS — DOM
// ═══════════════════════════════════════════
import { fmt, fmtPct } from './formatters.js';

/**
 * Atualiza o elemento de variação de uma métrica.
 * Exibe: ▲ R$ X,XX (Y%) — sem texto adicional
 * @param {string}  id            — id do elemento
 * @param {number}  valor         — diferença absoluta (pode ser negativa)
 * @param {number|null} pct       — variação percentual já em % (ex: 4.5 = 4.5%) ou null
 * @param {boolean} isPositivoBom — true = verde quando positivo; false = invertido (gastos)
 */
export function setVariation(id, valor, pct, isPositivoBom = true) {
  const el = document.getElementById(id);
  if (!el || valor == null) return;

  const positivo = valor >= 0;
  const cls      = (positivo === isPositivoBom) ? 'pos' : 'neg';
  const sinal    = positivo ? '▲' : '▼';
  const abs      = Math.abs(valor).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const pctStr   = pct != null ? ` (${Math.abs(pct).toFixed(1)}%)` : '';

  el.className = `metric-variation ${cls}`;
  el.textContent = `${sinal} R$ ${abs}${pctStr}`;
}

/** Remove o spinner de um elemento pelo id. */
export function stopSpinner(id) {
  const el = document.getElementById(id);
  if (el) el.style.display = 'none';
}

/** Exibe mensagem de status no badge. */
export function showStatus(msg, color = 'var(--text-muted)') {
  const el = document.getElementById('status-badge');
  if (el) { el.textContent = msg; el.style.color = color; }
}