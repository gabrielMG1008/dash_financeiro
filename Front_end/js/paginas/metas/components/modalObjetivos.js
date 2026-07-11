// ═══════════════════════════════════════════
//  COMPONENT — MODAL DE OBJETIVOS (Metas)
//  Um modal por painel: lista + criar + priorizar
// ═══════════════════════════════════════════
import {
  fetchObjetivos,
  criarObjetivo,
  definirFoco,
  concluirObjetivo,
  deletarObjetivo
} from '../services/metasServices.js';
import { carregarBarrasProgresso } from './barrasProgresso.js';
import { carregarFocoAtual } from './focoAtual.js';
import { carregarCarrosselEmblemas } from './carrosselEmblemas.js';

let painelAtual = null;

const SIMBOLOS = { BRL: 'R$', USD: '$', EUR: '€' };
const fmtMoeda = (v, moeda = 'BRL') =>
  `${SIMBOLOS[moeda] ?? 'R$'} ${Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export async function abrirModalObjetivos(painel) {
  painelAtual = painel;

  const modal  = document.getElementById('metasModal');
  const titulo = document.getElementById('metasModalTitulo');

  const LABELS = { investimentos: 'Investimento', negocios: 'Negócios', pessoal: 'Pessoal' };
  titulo.innerText = `Objetivos — ${LABELS[painel] ?? painel}`;

  modal.style.display = 'flex';
  modal.onclick = (e) => { if (e.target === modal) fecharModalObjetivos(); };

  await renderizarLista();
}

export function fecharModalObjetivos() {
  document.getElementById('metasModal').style.display = 'none';
}

async function renderizarLista() {
  const corpo = document.getElementById('metasModalCorpo');
  corpo.innerHTML = '<div class="loading"><span class="spinner"></span>carregando…</div>';

  try {
    const todos = await fetchObjetivos();
    const objetivos = todos.filter(o => o.painel === painelAtual);

    const linhasAtivas = objetivos.filter(o => !o.concluido).map(o => `
      <tr>
        <td style="padding:10px 8px;">
          <strong style="color:var(--text)">${o.nome}</strong>
          <span style="background:var(--bg-card2);color:var(--text-muted);font-size:9px;padding:2px 6px;border-radius:4px;margin-left:6px;">${o.moeda ?? 'BRL'}</span>
          <div style="font-size:10px;color:var(--text-dim);">${fmtMoeda(o.custo, o.moeda)} · falta ${fmtMoeda(o.falta, o.moeda)}</div>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <span style="color:${o.progresso_pct >= 75 ? 'var(--positive)' : o.progresso_pct >= 40 ? 'var(--accent)' : 'var(--warn)'};font-weight:600;">
            ${o.progresso_pct}%
          </span>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <button
            onclick="window.metasDefinirFoco('${o.id}')"
            style="background:${o.em_foco ? 'var(--positive)' : 'var(--bg-card2)'};color:${o.em_foco ? '#0e0e10' : 'var(--text-muted)'};border:none;border-radius:8px;padding:6px 12px;font-size:11px;font-weight:600;cursor:pointer;">
            ${o.em_foco ? '★ Foco' : 'Priorizar'}
          </button>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <button onclick="window.metasConcluir('${o.id}')" title="Marcar como concluído"
            style="background:none;border:1px solid var(--positive);color:var(--positive);border-radius:6px;padding:4px 8px;font-size:11px;cursor:pointer;">
            ✔
          </button>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <button onclick="window.metasDeletar('${o.id}')" title="Excluir"
            style="background:none;border:1px solid var(--negative);color:var(--negative);border-radius:6px;padding:4px 8px;font-size:11px;cursor:pointer;">
            ✕
          </button>
        </td>
      </tr>`).join('');

    corpo.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;margin-bottom:16px;">
        <thead>
          <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.05em;border-bottom:1px solid var(--border);">
            <th style="padding:8px;text-align:left;">Objetivo</th>
            <th style="padding:8px;text-align:center;">%</th>
            <th style="padding:8px;text-align:center;">Foco</th>
            <th style="padding:8px;text-align:center;">Concluir</th>
            <th style="padding:8px;text-align:center;">Excluir</th>
          </tr>
        </thead>
        <tbody>
          ${linhasAtivas || '<tr><td colspan="5" style="padding:16px;text-align:center;color:var(--text-dim);">Nenhum objetivo ainda.</td></tr>'}
        </tbody>
      </table>

      <!-- Formulário novo objetivo -->
      <div style="border-top:1px solid var(--border);padding-top:14px;">
        <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:0.05em;margin-bottom:10px;">Novo objetivo</div>
        <div style="display:flex;gap:8px;">
          <input id="novoObjetivoNome" type="text" placeholder="Nome do objetivo"
            style="flex:2;background:var(--bg-card2);border:1px solid var(--border);border-radius:8px;padding:8px 10px;color:var(--text);font-size:12px;">
          <input id="novoObjetivoCusto" type="number" placeholder="Custo" step="0.01"
            style="flex:1;background:var(--bg-card2);border:1px solid var(--border);border-radius:8px;padding:8px 10px;color:var(--text);font-size:12px;">
          <select id="novoObjetivoMoeda"
            style="background:var(--bg-card2);border:1px solid var(--border);border-radius:8px;padding:8px 10px;color:var(--text);font-size:12px;">
            <option value="BRL">R$ BRL</option>
            <option value="USD">$ USD</option>
            <option value="EUR">€ EUR</option>
          </select>
          <button onclick="window.metasCriarObjetivo()"
            style="background:var(--accent);color:#0e0e10;border:none;border-radius:8px;padding:8px 16px;font-size:12px;font-weight:600;cursor:pointer;">
            ✏️ Criar
          </button>
        </div>
      </div>`;

  } catch (e) {
    corpo.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Ações chamadas pelos botões ──────────────────────────

export async function metasCriarObjetivo() {
  const nome  = document.getElementById('novoObjetivoNome').value.trim();
  const custo = parseFloat(document.getElementById('novoObjetivoCusto').value);
  const moeda = document.getElementById('novoObjetivoMoeda').value;

  if (!nome || !custo || custo <= 0) {
    alert('Preencha nome e custo válidos.');
    return;
  }

  await criarObjetivo(nome, custo, painelAtual, moeda);
  await renderizarLista();
  await atualizarTudo();
}

export async function metasDefinirFoco(id) {
  await definirFoco(id);
  await renderizarLista();
  await atualizarTudo();
}

export async function metasConcluir(id) {
  if (!confirm('Marcar este objetivo como concluído?')) return;
  await concluirObjetivo(id);
  await renderizarLista();
  await atualizarTudo();
}

export async function metasDeletar(id) {
  if (!confirm('Tem certeza que deseja excluir este objetivo?')) return;
  await deletarObjetivo(id);
  await renderizarLista();
  await atualizarTudo();
}

async function atualizarTudo() {
  await carregarBarrasProgresso();
  await carregarFocoAtual();
  await carregarCarrosselEmblemas();
}