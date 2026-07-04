// ═══════════════════════════════════════════
//  SERVICE — INVESTIMENTOS
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

export async function fetchInvestResumo(mes) {
  const res = await fetch(`${API}/investimentos/resumo?mes=${mes}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchCarteira() {
  const res = await fetch(`${API}/investimentos/carteira`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchHistoricoMensal() {
  const res = await fetch(`${API}/investimentos/historico/mensal`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchDividendos() {
  const res = await fetch(`${API}/investimentos/dividendos`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchCarteiraDetalhada() {
  const res = await fetch(`${API}/investimentos/carteira/detalhada`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchProventosEsperados() {
  const res = await fetch(`${API}/investimentos/proventos/esperados`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchDividendosPorTicker() {
  const res = await fetch(`${API}/investimentos/dividendos/por-ticker`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchDividendosIdentificados() {
  const res = await fetch(`${API}/investimentos/dividendos/identificados`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}