// ═══════════════════════════════════════════
//  SIMULADORES — "e se eu comprar…?"
//  Investimentos: cotas de um ativo → custo, preço médio,
//                 pesos, renda mensal, bola de neve, saldo.
//  Pessoal: uma compra sem retorno → saldo, reserva, metas,
//           faturas dos próximos meses, custo de oportunidade.
//  Só calculam: nada é comprado nem salvo.
// ═══════════════════════════════════════════
import { API } from '../../config/api.js';
import { fmt } from '../../utils/formatters.js';
import { abrirModal } from '../investimento/components/investModais.js';

const esc = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = (v, c = 1) => Number(v).toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
const seta = (a, b, f = fmt) => `${f(a)} <span class="sim-seta">→</span> <b>${f(b)}</b>`;
const mesBR = m => { const [a, mm] = m.split('-'); return new Date(+a, +mm - 1, 1).toLocaleDateString('pt-BR', { month: 'short', year: '2-digit' }); };

async function postar(rota, corpo) {
  const r = await fetch(`${API}/simulador/${rota}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo)
  });
  const d = await r.json().catch(() => null);
  if (!r.ok || !d || d.erro) throw new Error(d?.erro || `HTTP ${r.status}`);
  return d;
}

function aviso(tipo, texto) {   // tipo: ok | atencao | ruim
  const cor = { ok: 'var(--positive)', atencao: 'var(--warn)', ruim: 'var(--negative)' }[tipo];
  const icone = { ok: '✓', atencao: '!', ruim: '✕' }[tipo];
  return `<div class="sim-aviso" style="--c:${cor}"><span>${icone}</span><div>${texto}</div></div>`;
}

function debounce(fn, ms = 600) {
  let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

// ══ INVESTIMENTOS ════════════════════════════════════════
function resultadoInvest(d) {
  const avisos = [];
  if (d.conta && !d.conta.erro) {
    if (d.conta.falta > 0) avisos.push(aviso('ruim', `Faltam <b>${fmt(d.conta.falta)}</b> na conta para essa compra.`));
    else if (d.conta.fica_abaixo_da_reserva) avisos.push(aviso('atencao',
      `Depois da compra o saldo da conta (${fmt(d.conta.saldo_depois)}) fica abaixo da sua reserva de segurança (${fmt(d.conta.reserva_seguranca)}).`));
    else avisos.push(aviso('ok', `Cabe no saldo da conta sem mexer na reserva de segurança.`));
  }
  const fin = [d.antes.juros_credito_pct, d.depois.juros_credito_pct];
  if (fin[1] < fin[0] - 0.5) avisos.push(aviso('ok',
    `Diminui a dependência de juros e crédito (CRIs + bancos): ${num(fin[0])}% → <b>${num(fin[1])}%</b>.`));
  else if (fin[1] > fin[0] + 0.5) avisos.push(aviso('atencao',
    `Aumenta a dependência de juros e crédito (CRIs + bancos): ${num(fin[0])}% → <b>${num(fin[1])}%</b>.`));
  const maior = d.depois.ativos[0];
  if (maior && maior.peso_pct >= 40) avisos.push(aviso('atencao',
    `${esc(maior.ticker)} fica com ${num(maior.peso_pct)}% da carteira: se ele oscilar, a carteira sente.`));

  const pesos = (a, b, chave) => {
    const mapa = Object.fromEntries(a.map(x => [x[chave], x.peso_pct]));
    return b.map(x => `
      <div class="sim-peso">
        <span class="sim-peso-nome">${esc(x[chave === 'id' ? 'nome' : chave])}</span>
        <div class="sim-barra"><div class="sim-barra-antes" style="width:${mapa[x[chave]] || 0}%"></div>
          <div class="sim-barra-depois" style="width:${x.peso_pct}%"></div></div>
        <span class="sim-peso-val">${num(mapa[x[chave]] || 0)}% → <b>${num(x.peso_pct)}%</b></span>
      </div>`).join('');
  };

  return `
    ${avisos.join('')}
    <div class="sim-cards">
      <div class="sim-card"><div class="sim-rot">Você paga</div><div class="sim-val">${fmt(d.total_pagar)}</div>
        <div class="sim-sub">${d.cotas} × ${fmt(d.preco)} + ~${fmt(d.taxas)} de taxas da B3</div></div>
      <div class="sim-card"><div class="sim-rot">Cotas de ${esc(d.ticker)}</div><div class="sim-val">${d.cotas_antes} → ${d.cotas_depois}</div>
        <div class="sim-sub">${d.ja_tem ? `preço médio ${seta(d.preco_medio_antes, d.preco_medio_depois)}` : `ativo novo · ${esc(d.segmento)}`}</div></div>
      <div class="sim-card"><div class="sim-rot">Renda mensal estimada</div>
        <div class="sim-val" style="color:var(--positive)">+${fmt(d.renda_extra_mes)}<span class="sim-sub">/mês</span></div>
        <div class="sim-sub">carteira ${seta(d.antes.renda_mensal, d.depois.renda_mensal)}/mês
          ${d.dy_12m_pct ? `· DY 12m ${num(d.dy_12m_pct, 2)}%` : ''}</div></div>
      ${d.bola_de_neve ? `<div class="sim-card"><div class="sim-rot">Bola de neve (1 cota/mês)</div>
        <div class="sim-val">${num(d.bola_de_neve.antes_pct)}% → ${num(d.bola_de_neve.depois_pct)}%</div>
        <div class="sim-sub">precisa de ${num(d.bola_de_neve.cotas_para_1_por_mes)} cotas</div></div>` : ''}
    </div>
    <div class="sim-sub" style="margin:-4px 0 12px;">Proventos: ${esc(d.fonte_dividendo)}. Rendimento passado não garante o futuro.</div>

    ${d.conta && !d.conta.erro ? `<div class="sim-linha">Saldo da conta: ${seta(d.conta.saldo_antes, d.conta.saldo_depois)}</div>` : ''}
    <div class="sim-linha">Patrimônio na bolsa: ${seta(d.antes.total, d.depois.total)}</div>

    <div class="sim-secao">Por tipo de investimento <span class="sim-legenda"><i class="l-antes"></i>hoje <i class="l-depois"></i>depois</span></div>
    ${pesos(d.antes.segmentos, d.depois.segmentos, 'id')}
    ${d.segmento_info?.o_que_afeta ? `<div class="sim-sub" style="margin-top:4px;">${esc(d.segmento)}: o que pode derrubar é ${esc(d.segmento_info.o_que_afeta)}.</div>` : ''}
    <div class="sim-secao">Por ativo</div>
    ${pesos(d.antes.ativos, d.depois.ativos, 'ticker')}
    ${d.sem_cotacao?.length ? `<div class="sim-sub">Sem cotação agora (usado o preço médio): ${esc(d.sem_cotacao.join(', '))}</div>` : ''}`;
}

export function abrirSimuladorInvest(tickerInicial = '') {
  const box = abrirModal('Simular compra de investimento', `
    <div class="sim-form">
      <label>Código<input id="sim-ticker" type="text" placeholder="ex.: BTLG11" value="${esc(tickerInicial)}" autocomplete="off"></label>
      <label>Cotas
        <div class="sim-qtd"><button type="button" data-d="-1">−</button><input id="sim-cotas" type="number" min="1" value="10"><button type="button" data-d="1">+</button></div>
      </label>
      <label class="sim-check"><input id="sim-saldo" type="checkbox" checked> pagar com o saldo da conta</label>
    </div>
    <div id="sim-resultado" class="sim-sub" style="padding:8px 0;">Digite um código e a quantidade de cotas.</div>`);
  const $ = id => box.querySelector(id);

  const rodar = async () => {
    const ticker = $('#sim-ticker').value.trim();
    const cotas = parseInt($('#sim-cotas').value, 10);
    const out = $('#sim-resultado');
    if (!ticker || !(cotas > 0)) return;
    out.innerHTML = '<div class="loading"><span class="spinner"></span>calculando…</div>';
    try {
      const d = await postar('investimento', { ticker, cotas, usar_saldo: $('#sim-saldo').checked });
      if (box.isConnected) out.innerHTML = resultadoInvest(d);
    } catch (e) {
      if (box.isConnected) out.innerHTML = `<div class="error-state">${esc(e.message)}</div>`;
    }
  };
  const rodarDepois = debounce(rodar);
  $('#sim-ticker').addEventListener('input', e => { e.target.value = e.target.value.toUpperCase(); rodarDepois(); });
  $('#sim-cotas').addEventListener('input', rodarDepois);
  $('#sim-saldo').addEventListener('change', rodar);
  box.querySelectorAll('.sim-qtd button').forEach(b => b.addEventListener('click', () => {
    const i = $('#sim-cotas'); i.value = Math.max(1, (parseInt(i.value, 10) || 0) + Number(b.dataset.d)); rodarDepois();
  }));
  if (tickerInicial) rodar();
  $('#sim-ticker').focus();
}

// ══ PESSOAL ══════════════════════════════════════════════
function resultadoPessoal(d) {
  const avisos = [];
  if (d.saldo_depois < 0) avisos.push(aviso('ruim', `O saldo da conta ficaria negativo (${fmt(d.saldo_depois)}).`));
  else if (d.saldo_depois < d.reserva_seguranca) avisos.push(aviso('atencao',
    `O saldo fica abaixo da sua reserva de segurança (${fmt(d.reserva_seguranca)} = 6 meses de custo de vida):
     de ${num(d.meses_de_reserva_antes)} para <b>${num(d.meses_de_reserva_depois)} meses</b> de despesas cobertas.`));
  else avisos.push(aviso('ok', `Cabe sem tocar na reserva de segurança: ainda sobram ${num(d.meses_de_reserva_depois)} meses de despesas cobertas.`));

  const piores = d.faturas.filter(f => f.alerta);
  if (d.forma === 'parcelado') {
    avisos.push(piores.length
      ? aviso('atencao', `Em ${piores.length} mês(es) as parcelas passam de 30% da sua renda média
          (pior: ${mesBR(piores[0].mes)}, ${num(Math.max(...piores.map(p => p.pct_renda)))}%).`)
      : aviso('ok', `As parcelas ficam abaixo de 30% da sua renda média em todos os meses.`));
    if (d.juros_pagos > 0) avisos.push(aviso('atencao', `Os juros custam <b>${fmt(d.juros_pagos)}</b> a mais (${fmt(d.total_pago)} no total).`));
  }
  if (d.sobra_media <= 0) avisos.push(aviso('ruim', `Nos últimos meses os gastos foram maiores ou iguais à renda: não há sobra para repor esse valor.`));

  return `
    ${avisos.join('')}
    <div class="sim-cards">
      <div class="sim-card"><div class="sim-rot">${d.forma === 'parcelado' ? `${d.parcelas}x de` : 'À vista'}</div>
        <div class="sim-val">${fmt(d.parcela)}</div>
        <div class="sim-sub">${d.forma === 'parcelado' ? `total ${fmt(d.total_pago)}${d.juros_mes_pct ? ` · ${num(d.juros_mes_pct, 2)}% a.m.` : ' · sem juros'}` : 'sai tudo agora'}</div></div>
      <div class="sim-card"><div class="sim-rot">Equivale a</div>
        <div class="sim-val">${d.dias_de_renda != null ? `${num(d.dias_de_renda)} dias` : '—'}</div>
        <div class="sim-sub">da sua renda média · ${d.pct_renda_mes != null ? `${num(d.pct_renda_mes)}% de um mês` : ''}</div></div>
      <div class="sim-card"><div class="sim-rot">Para repor</div>
        <div class="sim-val">${d.meses_de_sobra != null ? `${num(d.meses_de_sobra)} meses` : '—'}</div>
        <div class="sim-sub">guardando a sobra média de ${fmt(d.sobra_media)}/mês</div></div>
    </div>

    <div class="sim-linha">Saldo da conta ${d.forma === 'parcelado' ? '(depois da 1ª parcela)' : ''}: ${seta(d.saldo_antes, d.saldo_depois)}</div>

    ${d.faturas.length ? `<div class="sim-secao">Parcelas nos próximos meses</div>
      <table class="sim-tabela"><thead><tr><th>Mês</th><th>Já parcelado</th><th>+ esta</th><th>Total</th><th>% da renda</th></tr></thead>
      <tbody>${d.faturas.map(f => `<tr class="${f.alerta ? 'sim-alerta' : ''}"><td>${mesBR(f.mes)}</td><td>${fmt(f.ja_comprometido)}</td>
        <td>${fmt(f.nova_parcela)}</td><td>${fmt(f.total)}</td><td>${f.pct_renda != null ? num(f.pct_renda) + '%' : '—'}</td></tr>`).join('')}</tbody></table>
      <div class="sim-sub">"Já parcelado" vem das faturas do cartão já baixadas.</div>` : ''}

    ${d.metas.length && !d.metas[0].erro ? `<div class="sim-secao">Suas metas</div>
      ${d.metas.map(m => `<div class="sim-linha">${esc(m.nome)}: ${num(m.antes_pct)}% → <b style="color:var(--negative)">${num(m.depois_pct)}%</b></div>`).join('')}` : ''}

    ${d.oportunidade ? `<div class="sim-secao">Se esse dinheiro fosse investido</div>
      <div class="sim-linha">A 100% do CDI (${num(d.oportunidade.cdi_ano_pct, 2)}% a.a., antes do IR), ${fmt(d.valor)} viraria
        <b>${fmt(d.oportunidade.em_1_anos)}</b> em 1 ano, <b>${fmt(d.oportunidade.em_3_anos)}</b> em 3 e <b>${fmt(d.oportunidade.em_5_anos)}</b> em 5,
        se o CDI ficasse igual.</div>` : ''}`;
}

export function abrirSimuladorCompra() {
  const box = abrirModal('Simular uma compra', `
    <div class="sim-form">
      <label style="flex:2">O que é<input id="simc-desc" type="text" placeholder="ex.: celular novo"></label>
      <label>Valor (R$)<input id="simc-valor" type="number" min="0" step="0.01" placeholder="0,00"></label>
      <label>Pagamento
        <select id="simc-forma"><option value="avista">À vista</option><option value="parcelado">Parcelado</option></select></label>
      <label class="simc-parc" style="display:none">Parcelas<input id="simc-parcelas" type="number" min="2" max="48" value="10"></label>
      <label class="simc-parc" style="display:none">Juros % a.m.<input id="simc-juros" type="number" min="0" step="0.01" value="0"></label>
    </div>
    <div id="simc-resultado" class="sim-sub" style="padding:8px 0;">Informe o valor da compra.</div>`);
  const $ = id => box.querySelector(id);

  const rodar = async () => {
    const valor = parseFloat($('#simc-valor').value);
    const out = $('#simc-resultado');
    if (!(valor > 0)) return;
    out.innerHTML = '<div class="loading"><span class="spinner"></span>calculando…</div>';
    try {
      const d = await postar('compra', {
        valor, forma: $('#simc-forma').value, parcelas: parseInt($('#simc-parcelas').value, 10) || 1,
        juros_mes_pct: parseFloat($('#simc-juros').value) || 0, descricao: $('#simc-desc').value
      });
      if (box.isConnected) out.innerHTML = resultadoPessoal(d);
    } catch (e) {
      if (box.isConnected) out.innerHTML = `<div class="error-state">${esc(e.message)}</div>`;
    }
  };
  const rodarDepois = debounce(rodar);
  ['#simc-valor', '#simc-parcelas', '#simc-juros'].forEach(id => $(id).addEventListener('input', rodarDepois));
  $('#simc-forma').addEventListener('change', e => {
    box.querySelectorAll('.simc-parc').forEach(el => el.style.display = e.target.value === 'parcelado' ? '' : 'none');
    rodar();
  });
  $('#simc-valor').focus();
}
