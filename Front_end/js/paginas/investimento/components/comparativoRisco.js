// ═══════════════════════════════════════════
//  MODAIS — Comparado com índices · Risco e concentração
//  Abrem pelo painel direito ("Mais opções"), na mesma
//  janela dos outros (reserva, bola de neve, aportes…).
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';
import { fmt } from '../../../utils/formatters.js';
import { abrirModal } from './investModais.js';

const esc = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = (v, casas = 1) => Number(v).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
const pct = (v, casas = 1) => v == null ? '—' : `${v >= 0 ? '+' : ''}${num(v, casas)}%`;
const cor = v => v == null ? 'var(--text-muted)' : v >= 0 ? 'var(--positive)' : 'var(--negative)';
const dataBR = iso => iso ? new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR') : '—';
const sinal = v => `${v >= 0 ? '+' : '−'}${fmt(Math.abs(v))}`;
const carregando = t => `<div class="loading"><span class="spinner"></span>${t}</div>`;

async function getJSON(url) {
  const r = await fetch(url);
  const d = await r.json().catch(() => null);
  if (!r.ok || !d || d.erro) throw new Error(d?.erro || `HTTP ${r.status}`);
  return d;
}

// ══ Comparado com CDI, IPCA e Ibovespa ═══════════════════
function explicarComparativo(d) {
  const c = d.carteira;
  const idx = Object.fromEntries(d.indices.filter(i => !i.erro).map(i => [i.nome, i]));
  const frases = [
    `Desde <b>${dataBR(d.inicio)}</b> você colocou <b>${fmt(d.aplicado_liquido)}</b> na bolsa (já descontadas as vendas).
     Hoje isso vale ${fmt(c.valor_hoje)}, e você ainda recebeu ${fmt(c.proventos)} de proventos:
     <b>${fmt(c.valor_final)}</b> no total, ${c.ganho >= 0 ? 'um ganho' : 'uma perda'} de <b>${fmt(Math.abs(c.ganho))}</b>.`
  ];
  if (idx.CDI) {
    const d1 = idx.CDI.diferenca;
    frases.push(`<b>CDI</b> é o que rende uma caixinha ou um CDB de 100% do CDI, sem risco de queda.
      Se o mesmo dinheiro tivesse ido para lá, nas mesmas datas, você teria ${fmt(idx.CDI.valor_final)}:
      sua carteira está <b style="color:${cor(d1)}">${fmt(Math.abs(d1))} ${d1 >= 0 ? 'à frente' : 'atrás'}</b>.
      ${d1 < 0 ? 'Ou seja, até agora o risco da bolsa não foi compensado frente ao CDI.' : 'Ou seja, até agora o risco da bolsa compensou.'}`);
  }
  if (idx.IPCA) {
    const d2 = idx.IPCA.diferenca;
    frases.push(`<b>IPCA</b> é a inflação. Ficar acima dele quer dizer que o dinheiro ganhou poder de compra; abaixo, perdeu.
      Sua carteira está <b style="color:${cor(d2)}">${fmt(Math.abs(d2))} ${d2 >= 0 ? 'acima' : 'abaixo'}</b> da inflação do período.`);
  }
  if (idx.Ibovespa) {
    const d3 = idx.Ibovespa.diferenca;
    frases.push(`<b>Ibovespa</b> é a média das ações da bolsa. Comparar com ele mostra se as suas escolhas foram melhores
      do que "comprar a bolsa inteira": você está <b style="color:${cor(d3)}">${fmt(Math.abs(d3))} ${d3 >= 0 ? 'à frente' : 'atrás'}</b>.`);
  }
  return `
    <div class="cr-explica">
      <div class="cr-explica-titulo">Em palavras simples</div>
      ${frases.map(f => `<p>${f}</p>`).join('')}
      <p class="cr-explica-uso"><b>Como isso ajuda:</b> é um placar para acompanhar ao longo dos anos se vale a pena manter
      dinheiro na bolsa em vez do CDI, e se você está ganhando da inflação. Não é sinal de compra ou venda:
      em períodos curtos (menos de 3 a 5 anos) a bolsa oscila muito, e FIIs e ações costumam sofrer quando a Selic está alta.</p>
    </div>`;
}

function tabelaComparativo(d) {
  const c = d.carteira;
  const linhas = [
    { nome: c.nome, final: c.valor_final, ganho: c.ganho, xirr: c.xirr_pct, dif: null, destaque: true },
    ...d.indices.map(i => i.erro ? { nome: i.nome, erro: true }
      : { nome: i.nome, final: i.valor_final, ganho: i.ganho, xirr: i.xirr_pct, dif: i.diferenca, ate: i.atualizado_ate })
  ];
  return `
    <table class="cr-tabela">
      <thead><tr><th></th><th>Teria hoje</th><th>Ganho</th><th>% ao ano</th><th>Sua carteira em relação a ele</th></tr></thead>
      <tbody>${linhas.map(l => l.erro ? `
        <tr><td>${esc(l.nome)}</td><td colspan="4" class="cr-sub">indisponível agora</td></tr>` : `
        <tr class="${l.destaque ? 'cr-destaque' : ''}">
          <td>${esc(l.nome)}${l.ate ? `<div class="cr-sub">dados até ${dataBR(l.ate)}</div>` : ''}</td>
          <td>${fmt(l.final)}</td>
          <td style="color:${cor(l.ganho)}">${sinal(l.ganho)}</td>
          <td style="color:${cor(l.xirr)}">${pct(l.xirr, 2)}</td>
          <td style="color:${cor(l.dif)}">${l.dif == null ? '—' : `${sinal(l.dif)} ${l.dif >= 0 ? 'à frente' : 'atrás'}`}</td>
        </tr>`).join('')}
      </tbody>
    </table>
    <div class="cr-sub" style="margin-top:6px;">
      "% ao ano" é a rentabilidade anual equivalente, considerando a data de cada compra.
      Só a bolsa entra aqui (notas de negociação); a renda fixa está logo abaixo.
      ${d.sem_cotacao?.length ? ` Sem cotação agora (usado o preço médio): ${esc(d.sem_cotacao.join(', '))}.` : ''}
    </div>`;
}

async function desenharRendaFixa(el) {
  try {
    const d = await getJSON(`${API}/investimentos/renda-fixa`);
    if (!el.isConnected) return;
    const mesBR = iso => new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR', { month: 'short', year: '2-digit' });
    const ativos = d.tipos.filter(t => t.saldo_atual > 0);
    const zerados = d.tipos.filter(t => t.saldo_atual <= 0).map(t => t.tipo);

    const linha = t => {
      if (t.pct_do_cdi == null) {
        return `<p><b>${esc(t.tipo)}</b> (${fmt(t.saldo_atual)}): ainda não deu para medir. Em todos os meses disponíveis
          houve aporte ou resgate, e aí não dá para separar o que é rendimento do que é dinheiro novo.
          Cada novo extrato de custódia de um mês sem movimentação permite calcular.</p>`;
      }
      const bom = t.pct_do_cdi >= 100;
      return `<p><b>${esc(t.tipo)}</b> (${fmt(t.saldo_atual)}) rendeu <b style="color:${bom ? 'var(--positive)' : 'var(--warn)'}">
        ${num(t.pct_do_cdi)}% do CDI</b> nos ${t.meses_validos} mês(es) sem movimentação.
        ${bom ? 'Está rendendo pelo menos o mesmo que o CDI.' : 'Está rendendo menos que o CDI: vale comparar com uma opção que pague 100% do CDI.'}
        ${t.aviso ? `<span class="cr-sub">${esc(t.aviso)}</span>` : ''}</p>`;
    };

    el.innerHTML = `
      <div class="cr-secao">Renda fixa e Tesouro em relação ao CDI</div>
      <div class="cr-explica">
        ${ativos.length ? ativos.map(linha).join('') : '<p>Nenhum saldo em renda fixa ou Tesouro no último extrato.</p>'}
        ${zerados.length ? `<p class="cr-sub">Zerado no último extrato: ${esc(zerados.join(', '))}.</p>` : ''}
        <p class="cr-sub">Medido pelos extratos de custódia de ${dataBR(d.primeiro_extrato)} a ${dataBR(d.ultimo_extrato)},
          com o saldo bruto (antes do IR).</p>
      </div>
      <details class="cr-detalhes"><summary>ver mês a mês</summary>
        ${d.tipos.map(t => `<div class="cr-detalhe-tipo">${esc(t.tipo)}</div>` + t.meses.map(m => `
          <div class="cr-sub">${mesBR(m.de)} → ${mesBR(m.ate)}: ${fmt(m.saldo_inicio)} → ${fmt(m.saldo_fim)}
            · CDI no período ${num(m.cdi_pct, 2)}%
            · ${m.pct_do_cdi != null ? `<b>${num(m.pct_do_cdi)}% do CDI</b>` : esc(m.obs)}</div>`).join('')).join('')}
      </details>`;
  } catch (e) {
    if (el.isConnected) el.innerHTML = `<div class="cr-secao">Renda fixa e Tesouro em relação ao CDI</div>
      <div class="cr-sub">${esc(e.message)}</div>`;
  }
}

export async function abrirModalComparativo() {
  const box = abrirModal('Sua carteira x CDI, inflação e Ibovespa', `
    <div id="cr-comparativo">${carregando('buscando CDI, IPCA e Ibovespa…')}</div>
    <div id="cr-renda-fixa" style="margin-top:18px;"></div>`);
  const elComp = box.querySelector('#cr-comparativo');
  desenharRendaFixa(box.querySelector('#cr-renda-fixa'));
  try {
    const d = await getJSON(`${API}/investimentos/comparativo`);
    if (!box.isConnected) return;
    elComp.innerHTML = explicarComparativo(d) + tabelaComparativo(d);
  } catch (e) {
    if (box.isConnected) elComp.innerHTML = `<div class="error-state">Erro no comparativo: ${esc(e.message)}</div>`;
  }
}

// ══ Risco e concentração ═════════════════════════════════
function explicarRisco(d) {
  const m = d.maior_posicao;
  const segs = d.segmentos || [];
  const top = segs[0];
  const c12 = d.carteira_12m;
  const itens = [];

  if (m) {
    itens.push(`<b>${esc(m.ticker)}</b> é o maior peso da carteira (<b>${num(m.peso_pct)}%</b>): se ele oscilar, a carteira sente.
      <span class="cr-tag">${esc(m.segmento)}</span>`);
  }
  if (top) {
    const outros = top.ativos.length > 1 ? ` (${esc(top.ativos.join(' + '))})` : '';
    itens.push(`Maior exposição: <b>${esc(top.nome)}</b>, com <b>${num(top.peso_pct)}%</b> da carteira${outros}.
      ${top.o_que_afeta ? `O que pode derrubar: ${esc(top.o_que_afeta)}.` : ''}`);
    // 2º segmento parecido (ex.: CRIs + bancos dependem dos dois de juros e crédito)
    const financeiro = segs.filter(g => ['cri', 'banco', 'seguros'].includes(g.id));
    const pesoFin = financeiro.reduce((t, g) => t + g.peso_pct, 0);
    const riscoUnico = financeiro.length > 1 && pesoFin >= 60;
    if (riscoUnico) {
      itens.push(`<span style="color:var(--warn)">Atenção:</span> ${financeiro.map(g => esc(g.nome)).join(' e ')}
        somam <b>${num(pesoFin)}%</b> e dependem do mesmo motor (juros e crédito). Na prática, é um risco só.`);
      itens.push(`<b>Para equilibrar:</b> o que não depende de juros e crédito, como FIIs de tijolo (logística, shoppings, lajes)
        ou ações de energia, saneamento e consumo.`);
    } else if (top.equilibra) {
      itens.push(`<b>Para equilibrar:</b> ${esc(top.equilibra)}. Eles compensam o risco de ${esc(top.nome)}.`);
    }
  }
  if (c12) {
    itens.push(c12.maior_queda_pct < 0
      ? `Pior queda nos últimos 12 meses: <b style="color:var(--negative)">${num(Math.abs(c12.maior_queda_pct))}%</b>
         (${dataBR(c12.queda_de)} → ${dataBR(c12.queda_ate)}).`
      : 'Sem queda nos últimos 12 meses.');
  }
  const semCadastro = segs.filter(g => g.sem_cadastro).flatMap(g => g.ativos);

  return `
    <div class="cr-explica">
      <div class="cr-explica-titulo">Resumo</div>
      <ul class="cr-lista">${itens.map(i => `<li>${i}</li>`).join('')}</ul>
      <div class="cr-sub" style="margin-top:6px;">Indica o tipo de investimento, não um ativo específico: a escolha dentro dele é sua.
        ${semCadastro.length ? ` Sem segmento cadastrado: ${esc(semCadastro.join(', '))}.` : ''}</div>
    </div>`;
}

function detalheRisco(d) {
  const barras = d.ativos.map(a => `
    <div class="cr-barra-linha">
      <span class="cr-barra-nome" title="${esc(a.segmento)}">${esc(a.ticker)}</span>
      <div class="cr-barra"><div style="width:${Math.min(a.peso_pct, 100)}%"></div></div>
      <span class="cr-barra-valor">${num(a.peso_pct)}%</span>
    </div>`).join('');
  const lin = (nome, r) => r ? `
    <tr><td>${nome}</td>
      <td>${r.volatilidade_pct == null ? '—' : num(r.volatilidade_pct) + '%'}</td>
      <td style="color:${r.maior_queda_pct < 0 ? 'var(--negative)' : 'var(--text-muted)'}">
        ${r.maior_queda_pct < 0 ? pct(r.maior_queda_pct) : 'sem queda'}
        <div class="cr-sub">${dataBR(r.queda_de)} → ${dataBR(r.queda_ate)}</div></td>
      <td style="color:${cor(r.retorno_12m_pct)}">${pct(r.retorno_12m_pct)}</td></tr>`
    : `<tr><td>${nome}</td><td colspan="3" class="cr-sub">indisponível</td></tr>`;
  return `
    <div class="cr-secao">Por tipo de investimento</div>
    ${(d.segmentos || []).map(g => `
      <div class="cr-barra-linha">
        <span class="cr-barra-nome cr-barra-seg">${esc(g.nome)}</span>
        <div class="cr-barra"><div style="width:${Math.min(g.peso_pct, 100)}%;background:#a78bfa;"></div></div>
        <span class="cr-barra-valor">${num(g.peso_pct)}%</span>
      </div>`).join('')}
    <div class="cr-secao" style="margin-top:16px;">Por ativo</div>
    ${barras}
    <div class="cr-secao" style="margin-top:16px;">Últimos 12 meses</div>
    <table class="cr-tabela">
      <thead><tr><th></th><th>Oscilação no ano</th><th>Maior queda</th><th>Retorno</th></tr></thead>
      <tbody>${lin('Sua carteira de hoje', d.carteira_12m)}${lin('Ibovespa', d.ibovespa_12m)}</tbody>
    </table>
    <div class="cr-sub" style="margin-top:6px;">Simula as quantidades que você tem hoje nos últimos 12 meses, sem proventos.
      ${d.sem_historico?.length ? ` Sem histórico: ${esc(d.sem_historico.join(', '))}.` : ''}</div>`;
}

export async function abrirModalRisco() {
  const box = abrirModal('Risco e concentração da carteira', carregando('calculando…'));
  try {
    const d = await getJSON(`${API}/investimentos/risco`);
    if (!box.isConnected) return;
    box.innerHTML = explicarRisco(d) + detalheRisco(d);
  } catch (e) {
    if (box.isConnected) box.innerHTML = `<div class="error-state">Erro no risco: ${esc(e.message)}</div>`;
  }
}
