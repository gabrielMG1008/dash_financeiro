// ═══════════════════════════════════════════
//  CENTRAL — "Ver resumo do dia" (voz + janela flutuante)
//
//  Ordem: resumo da IA → clima de Itapevi, Barueri e Alphaville
//  com a recomendação → notícias dos seus ativos. Ao terminar
//  de falar, mostra tudo escrito numa janela que pode ser
//  arrastada e fechada.
//
//  A voz é a do próprio navegador/Windows (speechSynthesis):
//  grátis e sem mandar nada para fora do computador.
// ═══════════════════════════════════════════
import { estadoCentral, carregarResumoIA, carregarMeusAtivos, itensIA, esc, linkSeguro, SEM_CHAVE_HTML } from '../pages/central.js';

const CIDADES_FALADAS = ['Itapevi', 'Barueri', 'Alphaville'];
let falando = false;
let falhasVoz = 0, frasesFaladas = 0;

// ── Texto para a voz ─────────────────────────────────────
const tickerFalado = t => t.replace(/^([A-Z]+)(\d+)$/, (_, l, n) => `${l.split('').join(' ')} ${n}`);
const pctFalado = v => `${v} por cento`;

function roteiro() {
  const partes = [];
  const h = new Date().getHours();
  partes.push(`${h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite'}, Gabriel. Este é o seu resumo do dia.`);

  const r = estadoCentral.resumo?.dados;
  if (r) {
    if (r.manchete) partes.push(r.manchete);
    r.itens.forEach((it, k) => {
      partes.push(`${k === 0 ? 'Primeiro' : k === r.itens.length - 1 ? 'Por último' : 'Depois'}: ${it.titulo}.`);
      partes.push(it.o_que_aconteceu);
      if (it.impacto) partes.push(`No dia a dia: ${it.impacto}`);
      if (it.oportunidade) partes.push(`Como se beneficiar: ${it.oportunidade}`);
    });
  } else {
    partes.push('O resumo das notícias não está disponível agora.');
  }

  const cidades = (estadoCentral.clima?.dados || []).filter(c => CIDADES_FALADAS.includes(c.local));
  if (cidades.length) {
    partes.push('Agora, o clima.');
    cidades.forEach(c => partes.push(
      `Em ${c.local}, ${c.temperatura} graus agora, ${c.condicao_agora.toLowerCase()}. ` +
      `Máxima de ${c.maxima} e mínima de ${c.minima}, com ${pctFalado(c.chuva_pct)} de chance de chuva.`));
    const todas = estadoCentral.clima.dados;
    const pior = todas.reduce((a, b) => (b.chuva_pct > a.chuva_pct ? b : a));
    partes.push(`Recomendação do dia: ${pior.recomendacao}`);
  }

  const ativos = estadoCentral.ativos?.ativos || [];
  const com = ativos.filter(a => a.noticias.length);
  if (com.length) {
    partes.push('Sobre os seus ativos.');
    com.forEach(a => partes.push(
      `${tickerFalado(a.ticker)} aparece em ${a.noticias.length === 1 ? 'uma notícia' : `${a.noticias.length} notícias`}: ${a.noticias[0].titulo}.`));
  } else if (ativos.length) {
    partes.push('Nenhum dos seus ativos apareceu nas notícias de hoje.');
  }
  partes.push('O texto completo está na tela.');
  return partes.filter(Boolean);
}

// ── Voz ──────────────────────────────────────────────────
function vozPtBr() {
  const vozes = speechSynthesis.getVoices();
  return vozes.find(v => v.lang === 'pt-BR' && /natural|online|francisca|antonio|thalita/i.test(v.name))
      || vozes.find(v => v.lang === 'pt-BR')
      || vozes.find(v => v.lang?.startsWith('pt'))
      || null;
}

function esperarVozes() {
  return new Promise(res => {
    if (speechSynthesis.getVoices().length) return res();
    speechSynthesis.addEventListener('voiceschanged', () => res(), { once: true });
    setTimeout(res, 1500);
  });
}

// Fala frase por frase: o Chrome corta falas longas no meio
function falar(frases, aoTerminar) {
  const voz = vozPtBr();
  let i = 0;
  falando = true;
  falhasVoz = 0; frasesFaladas = 0;
  const proxima = () => {
    if (!falando) return;
    if (i >= frases.length) { falando = false; aoTerminar(); return; }
    const u = new SpeechSynthesisUtterance(frases[i++]);
    u.lang = 'pt-BR';
    if (voz) u.voice = voz;
    u.rate = 1.05;
    let foi = false, comecou = false;
    const seguir = () => { if (!foi) { foi = true; proxima(); } };
    u.onstart = () => { comecou = true; frasesFaladas++; };
    u.onend = seguir;
    u.onerror = e => { if (e.error !== 'interrupted' && e.error !== 'canceled') falhasVoz++; seguir(); };
    speechSynthesis.speak(u);
    // alguns navegadores às vezes não começam a falar: não deixa a leitura travar
    setTimeout(() => { if (!comecou && !speechSynthesis.paused) seguir(); }, 2500);
  };
  proxima();
  return !!voz;
}

function pararVoz() {
  falando = false;
  speechSynthesis.cancel();
}

// ── Janela flutuante ─────────────────────────────────────
function janela() {
  let j = document.getElementById('resumo-flutuante');
  if (j) return j;
  j = document.createElement('div');
  j.id = 'resumo-flutuante';
  j.innerHTML = `
    <div class="rf-topo"><span class="rf-titulo">Resumo do dia</span>
      <div class="rf-acoes"></div>
      <button class="rf-fechar" title="Fechar">✕</button></div>
    <div class="rf-corpo"></div>`;
  document.body.appendChild(j);
  j.querySelector('.rf-fechar').onclick = () => { pararVoz(); j.remove(); };

  // arrastar pelo topo
  const topo = j.querySelector('.rf-topo');
  topo.addEventListener('mousedown', e => {
    if (e.target.closest('button')) return;
    const r = j.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top;
    const mover = ev => { j.style.left = `${ev.clientX - dx}px`; j.style.top = `${ev.clientY - dy}px`; j.style.right = 'auto'; j.style.bottom = 'auto'; };
    const soltar = () => { document.removeEventListener('mousemove', mover); document.removeEventListener('mouseup', soltar); };
    document.addEventListener('mousemove', mover);
    document.addEventListener('mouseup', soltar);
  });
  return j;
}

function modoLendo(j, semVozPt) {
  j.classList.add('rf-lendo');
  j.querySelector('.rf-acoes').innerHTML = '';
  j.querySelector('.rf-corpo').innerHTML = `
    <div class="rf-ondas"><span></span><span></span><span></span><span></span><span></span></div>
    <div class="rf-lendo-txt">Lendo o resumo do dia…</div>
    ${semVozPt ? '<div class="central-sub" style="text-align:center;">Não achei uma voz em português no Windows; usando a voz padrão.</div>' : ''}
    <div class="rf-botoes">
      <button class="rf-btn" id="rf-pausar">⏸ pausar</button>
      <button class="rf-btn" id="rf-pular">mostrar o texto agora</button>
    </div>`;
  j.querySelector('#rf-pausar').onclick = e => {
    if (speechSynthesis.paused) { speechSynthesis.resume(); e.target.textContent = '⏸ pausar'; }
    else { speechSynthesis.pause(); e.target.textContent = '▶ continuar'; }
  };
  j.querySelector('#rf-pular').onclick = () => { pararVoz(); modoTexto(j); };
}

function modoTexto(j) {
  j.classList.remove('rf-lendo');
  const b = estadoCentral.resumo;
  const r = b?.dados;
  const cidades = estadoCentral.clima?.dados || [];
  const pior = cidades.length ? cidades.reduce((a, c) => (c.chuva_pct > a.chuva_pct ? c : a)) : null;
  const ativos = (estadoCentral.ativos?.ativos || []).filter(a => a.noticias.length);

  j.querySelector('.rf-acoes').innerHTML = `
    <button class="rf-btn" id="rf-ouvir">🔊 ouvir de novo</button>
    <button class="rf-btn" id="rf-gerar" title="Pede um resumo novo para a IA">gerar de novo</button>`;
  j.querySelector('#rf-ouvir').onclick = () => iniciarResumoFalado();
  j.querySelector('#rf-gerar').onclick = async () => {
    j.querySelector('.rf-corpo').innerHTML = '<div class="loading"><span class="spinner"></span>a IA está lendo as notícias…</div>';
    await carregarResumoIA(true);
    modoTexto(j);
  };

  const avisoVoz = falhasVoz > 0 && frasesFaladas === 0
    ? '<div class="central-sub" style="color:var(--warn);margin-bottom:8px;">A voz não funcionou neste navegador. No Windows, confira em Configurações › Hora e idioma › Fala se há uma voz em português instalada.</div>'
    : '';
  j.querySelector('.rf-corpo').innerHTML = `
    ${avisoVoz}
    ${b?.sem_chave ? SEM_CHAVE_HTML : !r ? `<div class="error-state">A IA não respondeu: ${esc(b?.erro || '')}</div>` : `
      ${r.manchete ? `<div class="central-ia-manchete">${esc(r.manchete)}</div>` : ''}
      ${itensIA(r.itens)}
      <div class="central-sub">gerado por ${esc(r.servico || 'IA')}</div>`}

    ${cidades.length ? `<div class="rf-secao">Clima</div>
      ${cidades.filter(c => CIDADES_FALADAS.includes(c.local)).map(c => `
        <div class="rf-linha"><b>${esc(c.local)}</b> ${c.temperatura}° · ${esc(c.condicao_agora)} · ${c.minima}°/${c.maxima}° · ☂ ${c.chuva_pct}%</div>`).join('')}
      ${pior ? `<div class="rf-linha">💡 ${esc(pior.recomendacao)}</div>` : ''}` : ''}

    <div class="rf-secao">Seus ativos nas notícias</div>
    ${ativos.length ? ativos.map(a => `
      <div class="rf-linha"><b>${esc(a.ticker)}</b> ${a.noticias.map(n =>
        `<a href="${linkSeguro(n.link)}" target="_blank" rel="noopener noreferrer">${esc(n.titulo)}</a>`).join(' · ')}</div>`).join('')
      : '<div class="rf-linha central-sub">Nenhum dos seus ativos apareceu nas notícias de hoje.</div>'}`;
}

// ── Entrada ──────────────────────────────────────────────
export async function iniciarResumoFalado() {
  pararVoz();
  const j = janela();
  j.querySelector('.rf-acoes').innerHTML = '';
  j.querySelector('.rf-corpo').innerHTML = '<div class="loading"><span class="spinner"></span>preparando o resumo…</div>';

  // garante os três blocos (normalmente já carregados ao abrir a Central)
  const esperas = [];
  if (!estadoCentral.resumo?.dados) esperas.push(carregarResumoIA(false));
  if (!estadoCentral.ativos) esperas.push(carregarMeusAtivos());
  await Promise.all(esperas);
  if (!document.body.contains(j)) return;        // fechou enquanto carregava

  if (!('speechSynthesis' in window)) { modoTexto(j); return; }
  await esperarVozes();
  const temVozPt = !!vozPtBr();
  modoLendo(j, !temVozPt);
  falar(roteiro(), () => { if (document.body.contains(j)) modoTexto(j); });
}
