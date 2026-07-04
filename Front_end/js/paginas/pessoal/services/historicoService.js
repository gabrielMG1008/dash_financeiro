// ═══════════════════════════════════════════
//  SERVICE — HISTÓRICO
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

export async function fetchHistorico() {
  const res = await fetch(`${API}/financeiro/historico`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchHistoricoDetalhado() {
  const res = await fetch(`${API}/financeiro/historico/detalhado`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}