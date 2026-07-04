// ═══════════════════════════════════════════
//  UTILS — HELPERS
//  Apenas utilitários de apresentação visual.
//  Nenhum cálculo financeiro — esses ficam
//  exclusivamente no backend.
// ═══════════════════════════════════════════

/**
 * Calcula a média de um array numérico.
 * Usado apenas para a linha visual de equilíbrio
 * no gráfico histórico — não é dado financeiro.
 * @param {number[]} arr
 * @returns {number}
 */
export function calcMedia(arr) {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}