// ═══════════════════════════════════════════
//  SERVICE — ANÁLISE  →  /financeiro/analise
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

/**
 * Busca os dados de análise financeira.
 * Não requer parâmetro de mês (backend calcula sobre todo o histórico).
 * @returns {Promise<Object>}
 */
export async function fetchAnalise() {
  const res = await fetch(`${API}/financeiro/analise`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}