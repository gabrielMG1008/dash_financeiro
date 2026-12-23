// ═══════════════════════════════════════════
//  COMPONENTES — Comparativo com índices e Risco
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';
import { fmt } from '../../../utils/formatters.js';

const esc = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = (v, casas = 1) => v == null ? '—'
  : `${v >= 0 ? '+' : ''}${Number(v).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })}%`;
const cor = v => v == null ? 'var(--text-muted)' : v >= 0 ? 'var(--positive)' : 'var(--negative)';
const dataBR = iso => iso ? new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR') : '—';
const sinal = v => `${v >= 0 ? '+' : ''}${fmt(v)}`;

async function getJSON(url) {
  const r = await fetch(url);
  const d = await r.json().catch(() => null);
  if (!r.ok || !d || d.erro) throw new Error(d?.erro || `HTTP ${r.status}`);
  return d;
}

// ── Comparativo ─────────────────────────────────────────
export async function carregarComparativo() {
  const el = document.getElementById('invest-comparativo');
  if (!el) return;
  el.innerHTML = '<div class="loading"><span class="spinner"></span>buscando CDI, IPCA e Ibovespa…</div>';
  try {
    const d = await getJSON(`${API}/investimentos/comparativo`);
    const c = d.carteira;
    const linhas = [
      { nome: c.nome, final: c.valor_final, ganho: c.ganho, xirr: c.xirr_pct, dif: null, destaque: true },
      ...d.indices.map(i => i.erro
        ? { nome: i.nome, erro: i.erro }
        : { nome: i.nome, final: i.valor_final, ganho: i.ganho, xirr: i.xirr_pct, dif: i.diferenca, ate: i.atualizado_ate })
    ];

    const venceu = d.indices.filter(i => !i.erro && i.diferenca > 0).map(i => i.nome);
    const perdeu = d.indices.filter(i => !i.erro && i.diferenca <= 0).map(i => i.nome);
    let frase = '';
    if (venceu.length && !perdeu.length) frase = `Sua carteira está à frente de ${venceu.join(', ')}.`;
    else if (perdeu.length && !venceu.length) frase = `Sua carteira está atrás de ${perdeu.join(', ')}.`;
    else if (venceu.length) frase = `À frente de ${venceu.join(', ')}; atrás de ${perdeu.join(', ')}.`;

    el.innerHTML = `
      <div class="cr-frase">${esc(frase)}
        <span class="cr-sub">Mesmo dinheiro, nas mesmas datas, desde ${dataBR(d.inicio)} · aplicado líquido ${fmt(d.aplicado_liquido)}</span>
      </div>
      <table class="cr-tabela">
        <thead><tr><th></th><th>Teria hoje</th><th>Ganho</th><th>% ao ano</th><th>Sua carteira vs. índice</th></tr></thead>
        <tbody>${linhas.map(l => l.erro ? `
          <tr><td>${esc(l.nome)}</td><td colspan="4" class="cr-sub">indisponível agora</td></tr>` : `
          <tr class="${l.destaque ? 'cr-destaque' : ''}">
            <td>${esc(l.nome)}${l.ate ? `<div class="cr-sub">dados até ${dataBR(l.ate)}</div>` : ''}</td>
            <td>${fmt(l.final)}</td>
            <td style="color:${cor(l.ganho)}">${sinal(l.ganho)}</td>
            <td style="color:${cor(l.xirr)}">${pct(l.xirr, 2)}</td>
            <td style="color:${cor(l.dif)}">${l.dif == null ? '—' : sinal(l.dif)}</td>
          </tr>`).join('')}
        </tbody>
      </table>
      <div class="cr-sub" style="margin-top:8px;">
        A carteira conta o valor de hoje (${fmt(c.valor_hoje)}) + proventos recebidos (${fmt(c.proventos)}).
        ${esc(d.observacao)}
        ${d.sem_cotacao?.length ? ` Sem cotação agora (usado o preço médio): ${esc(d.sem_cotacao.join(', '))}.` : ''}
      </div>`;
  } catch (e) {
    el.innerHTML = `<div class="error-state">Erro no comparativo: ${esc(e.message)}</div>`;
  }
}

// ── Renda fixa x CDI (extratos de custódia) ─────────────
let rfAberto = false;

export async function carregarRendaFixa() {
  const el = document.getElementById('invest-renda-fixa');
  if (!el) return;
  try {
    const d = await getJSON(`${API}/investimentos/renda-fixa`);
    const mesBR = iso => new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR', { month: 'short', year: '2-digit' });
    el.innerHTML = `
      <div class="cr-frase" style="margin-bottom:6px;">Renda fixa e Tesouro x CDI
        <span class="cr-sub">Pelos extratos de custódia de ${dataBR(d.primeiro_extrato)} a ${dataBR(d.ultimo_extrato)}.
        Meses com aporte ou resgate ficam de fora da conta.</span></div>
      <table class="cr-tabela">
        <thead><tr><th></th><th>Saldo bruto</th><th>Rendeu</th><th>Meses usados</th></tr></thead>
        <tbody>${d.tipos.map(t => `
          <tr><td>${esc(t.tipo)}${t.aviso ? `<div class="cr-sub">${esc(t.aviso)}</div>` : ''}</td>
            <td>${fmt(t.saldo_atual)}</td>
            <td style="color:${t.pct_do_cdi == null ? 'var(--text-muted)' : t.pct_do_cdi >= 100 ? 'var(--positive)' : 'var(--warn)'}">
              ${t.pct_do_cdi == null ? '—' : `${t.pct_do_cdi.toLocaleString('pt-BR')}% do CDI`}</td>
            <td>${t.meses_validos} de ${t.meses.length}</td></tr>`).join('')}
        </tbody>
      </table>
      <button class="central-link-btn" style="margin-top:6px;font-size:11px;" onclick="crToggleRF()">
        ${rfAberto ? '▾' : '▸'} ver mês a mês</button>
      ${rfAberto ? d.tipos.map(t => `
        <div class="cr-sub" style="margin-top:8px;font-size:11px;color:var(--text);">${esc(t.tipo)}</div>
        ${t.meses.map(m => `<div class="cr-sub">${mesBR(m.de)} → ${mesBR(m.ate)}: ${fmt(m.saldo_inicio)} → ${fmt(m.saldo_fim)}
          · rendeu ${m.rendimento_pct == null ? '—' : m.rendimento_pct.toLocaleString('pt-BR') + '%'}
          · CDI ${m.cdi_pct.toLocaleString('pt-BR')}%
          · ${m.pct_do_cdi != null ? `<b>${m.pct_do_cdi.toLocaleString('pt-BR')}% do CDI</b>` : esc(m.obs)}</div>`).join('')}`).join('') : ''}`;
    window.crToggleRF = () => { rfAberto = !rfAberto; carregarRendaFixa(); };
  } catch (e) {
    el.innerHTML = `<div class="cr-sub">Renda fixa x CDI: ${esc(e.message)}</div>`;
  }
}

// ── Risco ───────────────────────────────────────────────
export async function carregarRisco() {
  const el = document.getElementById('invest-risco');
  if (!el) return;
  el.innerHTML = '<div class="loading"><span class="spinner"></span>calculando…</div>';
  try {
    const d = await getJSON(`${API}/investimentos/risco`);
    const maior = d.maior_posicao;
    const alerta = maior && maior.peso_pct >= 40
      ? `<span style="color:var(--warn)">${esc(maior.ticker)} sozinho pesa ${pct(maior.peso_pct).replace('+', '')} da carteira.</span>`
      : maior ? `Maior posição: ${esc(maior.ticker)} (${pct(maior.peso_pct).replace('+', '')}).` : '';

    const barras = d.ativos.map(a => `
      <div class="cr-barra-linha">
        <span class="cr-barra-nome">${esc(a.ticker)}</span>
        <div class="cr-barra"><div style="width:${Math.min(a.peso_pct, 100)}%"></div></div>
        <span class="cr-barra-valor">${a.peso_pct.toLocaleString('pt-BR')}%</span>
      </div>`).join('');

    const lin = (nome, r) => r ? `
      <tr><td>${nome}</td>
        <td>${r.volatilidade_pct == null ? '—' : r.volatilidade_pct.toLocaleString('pt-BR') + '%'}</td>
        <td style="color:${r.maior_queda_pct < 0 ? 'var(--negative)' : 'var(--text-muted)'}">${r.maior_queda_pct < 0 ? pct(r.maior_queda_pct) : 'sem queda'}<div class="cr-sub">${dataBR(r.queda_de)} → ${dataBR(r.queda_ate)}</div></td>
        <td style="color:${cor(r.retorno_12m_pct)}">${pct(r.retorno_12m_pct)}</td></tr>` :
      `<tr><td>${nome}</td><td colspan="3" class="cr-sub">indisponível</td></tr>`;

    el.innerHTML = `
      <div class="cr-grid">
        <div>
          <div class="cr-frase">${alerta}
            <span class="cr-sub">${d.total_ativos} ativos, que se comportam como ${d.ativos_efetivos.toLocaleString('pt-BR')}
            ativos de mesmo peso · ${d.classes.map(c => `${esc(c.classe)} ${c.peso_pct.toLocaleString('pt-BR')}%`).join(' · ')}</span>
          </div>
          ${barras}
        </div>
        <div>
          <table class="cr-tabela">
            <thead><tr><th>Últimos 12 meses</th><th>Oscilação (a.a.)</th><th>Maior queda</th><th>Retorno</th></tr></thead>
            <tbody>${lin('Sua carteira de hoje', d.carteira_12m)}${lin('Ibovespa', d.ibovespa_12m)}</tbody>
          </table>
          <div class="cr-sub" style="margin-top:8px;">
            Simula as quantidades que você tem hoje nos últimos 12 meses, sem proventos.
            Mostra quanto a carteira costuma oscilar, não o que vai acontecer.
            ${d.sem_historico?.length ? ` Sem histórico: ${esc(d.sem_historico.join(', '))}.` : ''}
          </div>
        </div>
      </div>`;
  } catch (e) {
    el.innerHTML = `<div class="error-state">Erro no risco: ${esc(e.message)}</div>`;
  }
}
