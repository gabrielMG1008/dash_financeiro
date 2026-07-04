// ═══════════════════════════════════════════
//  SERVICE — RESUMO  →  /financeiro/resumo
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

/**
 * Busca o resumo financeiro de um mês.
 * @param {string} mes — formato YYYY-MM
 * @returns {Promise<Object>}
 */
export async function fetchResumo(mes) {
  const res = await fetch(`${API}/financeiro/resumo?mes=${mes}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}