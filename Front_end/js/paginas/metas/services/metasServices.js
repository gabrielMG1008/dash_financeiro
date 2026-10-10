// ═══════════════════════════════════════════
//  SERVICE — METAS
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

export async function fetchResumoMetas() {
  const res = await fetch(`${API}/metas/resumo`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function fetchObjetivos() {
  const res = await fetch(`${API}/metas/objetivos`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function criarObjetivo(nome, custo, painel, moeda = 'BRL', peso = 1, prazo = null) {
  const res = await fetch(`${API}/metas/objetivos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nome, custo, painel, moeda, peso, prazo })
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function editarObjetivo(id, dados) {
  const res = await fetch(`${API}/metas/objetivos/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(dados)
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function definirFoco(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}/foco`, { method: 'POST' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function concluirObjetivo(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}/concluir`, { method: 'POST' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function deletarObjetivo(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}