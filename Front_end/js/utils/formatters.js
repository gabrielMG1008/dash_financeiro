// ═══════════════════════════════════════════
//  UTILS — FORMATTERS
// ═══════════════════════════════════════════

/**
 * Formata um número como moeda BRL.
 * @param {number|null} v
 * @returns {string}
 */
export const fmt = (v) =>
  v != null
    ? 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : '—';

/**
 * Formata um número decimal como percentual.
 * @param {number|null} v  — ex: 0.75 → "75.0%"
 * @returns {string}
 */
export const fmtPct = (v) =>
  v != null ? (Number(v) * 100).toFixed(1) + '%' : '—';

export function fmtMoney(valor) {
  return valor.toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL'
  });
}