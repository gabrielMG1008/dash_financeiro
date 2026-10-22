// ═══════════════════════════════════════════
//  COMPONENT — MODAL DE OBJETIVOS (Metas)
//  Lista + criar + editar + priorizar, com prazo
//  e peso efetivo (cresce 0,01/dia até o prazo)
// ═══════════════════════════════════════════
import {
  fetchObjetivos,
  criarObjetivo,
  editarObjetivo,
  definirFoco,
  concluirObjetivo,
  deletarObjetivo
} from '../services/metasServices.js';
import { carregarBarrasProgresso } from './barrasProgresso.js';
import { carregarFocoAtual } from './focoAtual.js';
import { carregarCarrosselEmblemas } from './carrosselEmblemas.js';

let painelAtual = null;
let editandoId  = null; // id do objetivo em edição, ou null

const SIMBOLOS = { BRL: 'R$', USD: '$', EUR: '€' };
const fmtMoeda = (v, moeda = 'BRL') =>
  `${SIMBOLOS[moeda] ?? 'R$'} ${Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const fmtData = iso => iso ? iso.split('-').reverse().join('/') : '';

function textoPrazo(o) {
  if (!o.prazo) return '';
  const d = o.dias_restantes;
  const plural = n => (Math.abs(n) === 1 ? '' : 's');
  if (d < 0)   return ` · <span style="color:var(--negative);">prazo vencido há ${-d} dia${plural(d)}</span>`;
  if (d === 0) return ` · <span style="color:var(--warn);">prazo é hoje</span>`;
  return ` · prazo ${fmtData(o.prazo)} (${d} dia${plural(d)})`;
}

const estiloInput = 'background:var(--bg-card2);border:1px solid var(--border);border-radius:8px;padding:8px 10px;color:var(--text);font-size:12px;';

export async function abrirModalObjetivos(painel) {
  painelAtual = painel;
  editandoId  = null;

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

function linhaEdicao(o) {
  return `
    <tr>
      <td colspan="5" style="padding:10px 8px;background:var(--bg-card2);border-radius:8px;">
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <input id="editNome-${o.id}" type="text" value="${o.nome}"
            style="flex:2;min-width:140px;${estiloInput}">
          <input id="editCusto-${o.id}" type="number" step="0.01" min="0" value="${o.custo ?? ''}" placeholder="Sem valor" title="Deixe vazio para um objetivo sem valor (só concluído ou não)"
            style="flex:1;min-width:80px;${estiloInput}">
          <select id="editMoeda-${o.id}" style="${estiloInput}">
            <option value="BRL" ${o.moeda === 'BRL' ? 'selected' : ''}>R$ BRL</option>
            <option value="USD" ${o.moeda === 'USD' ? 'selected' : ''}>$ USD</option>
            <option value="EUR" ${o.moeda === 'EUR' ? 'selected' : ''}>€ EUR</option>
          </select>
          <input id="editPeso-${o.id}" type="number" min="0.1" step="0.1" value="${o.peso ?? 1}" title="Peso base no cálculo global"
            style="width:70px;${estiloInput}">
          <input id="editPrazo-${o.id}" type="date" value="${o.prazo ?? ''}" title="Prazo (deixe vazio para remover)"
            style="${estiloInput}">
          <button onclick="window.metasSalvarEdicao('${o.id}')"
            style="background:var(--positive);color:#0e0e10;border:none;border-radius:8px;padding:8px 14px;font-size:12px;font-weight:600;cursor:pointer;">
            ✔ Salvar
          </button>
          <button onclick="window.metasCancelarEdicao()"
            style="background:none;border:1px solid var(--border);color:var(--text-muted);border-radius:8px;padding:8px 14px;font-size:12px;cursor:pointer;">
            Cancelar
          </button>
        </div>
      </td>
    </tr>`;
}

async function renderizarLista() {
  const corpo = document.getElementById('metasModalCorpo');
  corpo.innerHTML = '<div class="loading"><span class="spinner"></span>carregando…</div>';

  try {
    const todos = await fetchObjetivos();
    const objetivos = todos.filter(o => o.painel === painelAtual);

    const linhasAtivas = objetivos.filter(o => !o.concluido).map(o => {
      if (editandoId === o.id) return linhaEdicao(o);

      const pesoBase = Number(o.peso ?? 1);
      const pesoEf   = Number(o.peso_efetivo ?? pesoBase);
      const bonus    = pesoEf - pesoBase;
      const temValor = o.custo != null;

      return `
      <tr>
        <td style="padding:10px 8px;">
          <strong style="color:var(--text)">${o.nome}</strong>
          ${temValor ? `<span style="background:var(--bg-card2);color:var(--text-muted);font-size:9px;padding:2px 6px;border-radius:4px;margin-left:6px;">${o.moeda ?? 'BRL'}</span>` : ''}
          <span style="background:var(--accent2);color:#fff;font-size:9px;padding:2px 6px;border-radius:4px;margin-left:4px;"
                title="Peso base ${pesoBase.toFixed(2)} + bônus de prazo ${bonus.toFixed(2)}">peso ${pesoEf.toFixed(2)}</span>
          <div style="font-size:10px;color:var(--text-dim);">${temValor ? `${fmtMoeda(o.custo, o.moeda)} · falta ${fmtMoeda(o.falta, o.moeda)}` : 'sem valor · conta só como concluído ou não'}${textoPrazo(o)}</div>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <span style="color:${!temValor ? 'var(--text-dim)' : o.progresso_pct >= 75 ? 'var(--positive)' : o.progresso_pct >= 40 ? 'var(--accent)' : 'var(--warn)'};font-weight:600;" ${!temValor ? 'title="Sem valor: conta só como concluído ou não"' : ''}>
            ${temValor ? o.progresso_pct + '%' : '—'}
          </span>
        </td>
        <td style="padding:10px 8px;text-align:center;">
          <button
            onclick="window.metasDefinirFoco('${o.id}')"
            style="background:${o.em_foco ? 'var(--positive)' : 'var(--bg-card2)'};color:${o.em_foco ? '#0e0e10' : 'var(--text-muted)'};border:none;border-radius:8px;padding:6px 12px;font-size:11px;font-weight:600;cursor:pointer;">
            ${o.em_foco ? '★ Foco' : 'Priorizar'}
          </button>
        </td>
        <td style="padding:10px 8px;text-align:center;white-space:nowrap;">
          <button onclick="window.metasEditar('${o.id}')" title="Editar"
            style="background:none;border:1px solid var(--accent2);color:var(--accent2);border-radius:6px;padding:4px 8px;font-size:11px;cursor:pointer;margin-right:4px;">
            ✏️
          </button>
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
      </tr>`;
    }).join('');

    corpo.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;margin-bottom:16px;">
        <thead>
          <tr style="color:var(--text-muted);font-size:10px;text-transform:uppercase;letter-spacing:0.05em;border-bottom:1px solid var(--border);">
            <th style="padding:8px;text-align:left;">Objetivo</th>
            <th style="padding:8px;text-align:center;">%</th>
            <th style="padding:8px;text-align:center;">Foco</th>
            <th style="padding:8px;text-align:center;">Editar/Concluir</th>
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
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="novoObjetivoNome" type="text" placeholder="Nome do objetivo"
            style="flex:2;min-width:160px;${estiloInput}">
          <input id="novoObjetivoCusto" type="number" placeholder="Custo (opcional)" step="0.01" min="0"
            style="flex:1;min-width:90px;${estiloInput}">
          <select id="novoObjetivoMoeda" style="${estiloInput}">
            <option value="BRL">R$ BRL</option>
            <option value="USD">$ USD</option>
            <option value="EUR">€ EUR</option>
          </select>
          <input id="novoObjetivoPeso" type="number" placeholder="Peso" step="0.1" min="0.1" value="1" title="Peso base no cálculo global"
            style="width:70px;${estiloInput}">
          <input id="novoObjetivoPrazo" type="date" title="Prazo para conquistar (opcional)"
            style="${estiloInput}">
          <button onclick="window.metasCriarObjetivo()"
            style="background:var(--accent);color:#0e0e10;border:none;border-radius:8px;padding:8px 16px;font-size:12px;font-weight:600;cursor:pointer;">
            ✏️ Criar
          </button>
        </div>
        <div style="font-size:10px;color:var(--text-dim);margin-top:6px;">
          💡 Com prazo definido, o peso ganha +0,01 por dia até a data limite — quanto mais perto, mais o objetivo pesa no % global. Sem custo, o objetivo conta só como concluído ou não.
        </div>
      </div>`;

  } catch (e) {
    corpo.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

// ── Ações chamadas pelos botões ──────────────────────────

export async function metasCriarObjetivo() {
  const nome  = document.getElementById('novoObjetivoNome').value.trim();
  const custoTexto = document.getElementById('novoObjetivoCusto').value;
  const custo = custoTexto === '' ? null : parseFloat(custoTexto);
  const moeda = document.getElementById('novoObjetivoMoeda').value;
  const peso  = parseFloat(document.getElementById('novoObjetivoPeso').value) || 1;
  const prazo = document.getElementById('novoObjetivoPrazo').value || null;

  if (!nome || (custo !== null && !(custo > 0))) {
    alert('Informe um nome e, se preencher o custo, um valor maior que zero.');
    return;
  }

  await criarObjetivo(nome, custo, painelAtual, moeda, peso, prazo);
  await renderizarLista();
  await atualizarTudo();
}

export function metasEditar(id) {
  editandoId = id;
  renderizarLista();
}

export function metasCancelarEdicao() {
  editandoId = null;
  renderizarLista();
}

export async function metasSalvarEdicao(id) {
  const nome  = document.getElementById(`editNome-${id}`).value.trim();
  const custoTexto = document.getElementById(`editCusto-${id}`).value;
  const custo = custoTexto === '' ? null : parseFloat(custoTexto);
  const moeda = document.getElementById(`editMoeda-${id}`).value;
  const peso  = parseFloat(document.getElementById(`editPeso-${id}`).value) || 1;
  const prazo = document.getElementById(`editPrazo-${id}`).value || null;

  if (!nome || (custo !== null && !(custo > 0))) {
    alert('Informe um nome e, se preencher o custo, um valor maior que zero.');
    return;
  }

  await editarObjetivo(id, { nome, custo, painel: painelAtual, moeda, peso, prazo });
  editandoId = null;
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