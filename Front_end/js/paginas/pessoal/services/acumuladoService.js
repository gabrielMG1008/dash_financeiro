// ═══════════════════════════════════════════
//  SERVICE — ACUMULADO  →  /financeiro/acumulado
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

/**
 * Busca os dados acumulados de ganhos e gastos.
 * @returns {Promise<Array>}
 */
export async function fetchAcumulado() {
  const res = await fetch(`${API}/financeiro/acumulado`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}