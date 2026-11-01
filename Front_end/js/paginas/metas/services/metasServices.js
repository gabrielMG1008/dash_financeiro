// ═══════════════════════════════════════════
//  SERVICE — METAS
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

// Ao abrir a aba, vários componentes pedem o resumo ao mesmo tempo.
// Reaproveita a mesma resposta por alguns segundos em vez de repetir o pedido.
const TTL_RESUMO_MS = 3000;
let _resumo = { promessa: null, quando: 0 };

function invalidarResumo() {
  _resumo = { promessa: null, quando: 0 };
}

export function fetchResumoMetas() {
  const agora = Date.now();
  if (_resumo.promessa && agora - _resumo.quando < TTL_RESUMO_MS) {
    return _resumo.promessa;
  }

  const promessa = fetch(`${API}/metas/resumo`).then(res => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  });
  // Se der erro, não guarda a resposta ruim: o próximo pedido tenta de novo
  promessa.catch(() => { if (_resumo.promessa === promessa) invalidarResumo(); });

  _resumo = { promessa, quando: agora };
  return promessa;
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
  invalidarResumo();
  return res.json();
}

export async function editarObjetivo(id, dados) {
  const res = await fetch(`${API}/metas/objetivos/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(dados)
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  invalidarResumo();
  return res.json();
}

export async function definirFoco(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}/foco`, { method: 'POST' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  invalidarResumo();
  return res.json();
}

export async function concluirObjetivo(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}/concluir`, { method: 'POST' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  invalidarResumo();
  return res.json();
}

export async function deletarObjetivo(id) {
  const res = await fetch(`${API}/metas/objetivos/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  invalidarResumo();
  return res.json();
}