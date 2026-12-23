// ═══════════════════════════════════════════
//  PÁGINA — CENTRAL DE INTELIGÊNCIA (fase 1)
//  Clima da região, indicadores do dia e
//  manchetes por categoria, com link da fonte.
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

let categoriaAtiva = 'destaques';
let noticiasCache  = null;

// Último dado de cada bloco: usado pelo "Ver resumo do dia" (voz + janela)
export const estadoCentral = { clima: null, resumo: null, ativos: null };

// Texto vindo de feeds externos: sempre escapado antes de ir para o HTML
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const linkSeguro = u => /^https?:\/\//i.test(u || '') ? esc(u) : '#';

const hora = iso => iso
  ? new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
  : '—';

const fmtNum = (v, casas = 2) =>
  Number(v).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });

async function getBloco(nome, forcar) {
  const r = await fetch(`${API}/central/${nome}${forcar ? '?atualizar=1' : ''}`);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

function aviso(bloco) {
  if (!bloco.coletado_em) return `<span class="central-erro">sem dados: ${esc(bloco.erro)}</span>`;
  const quando = `coletado às ${hora(bloco.coletado_em)}`;
  return bloco.desatualizado
    ? `<span class="central-erro">⚠ não foi possível atualizar · mostrando dado ${quando}</span>`
    : `<span class="central-coleta">${quando}</span>`;
}

// ── Saudação ─────────────────────────────────────────────
function carregarSaudacao() {
  const agora = new Date();
  const h = agora.getHours();
  const saudacao = h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite';
  document.getElementById('central-saudacao').textContent = `${saudacao}, Gabriel`;
  const data = agora.toLocaleDateString('pt-BR', {
    weekday: 'long', day: '2-digit', month: 'long', year: 'numeric'
  });
  document.getElementById('central-data').textContent = data.charAt(0).toUpperCase() + data.slice(1);
}

// ── Clima: uma cidade de cada vez, girando ──────────────
const ICONE = c => c === 0 ? '☀️' : c <= 2 ? '🌤️' : c === 3 ? '☁️' : c <= 48 ? '🌫️'
  : c <= 55 ? '🌦️' : c <= 67 ? '🌧️' : c <= 82 ? '🌦️' : '⛈️';
const DIA = iso => new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' });
let rodizio = { i: 0, timer: null, pausado: false };

function cartaoCidade(c, total, i) {
  return `
    <div class="clima-cidade" onclick="centralSemana(${i})" title="Clique para ver a semana">
      <div class="clima-icone">${ICONE(c.codigo_agora ?? c.codigo_dia ?? 2)}</div>
      <div style="flex:1;min-width:0;">
        <div class="clima-nome">${esc(c.local)}</div>
        <div class="clima-temp">${c.temperatura}°<span class="central-sub"> sensação ${c.sensacao}°</span></div>
        <div class="central-sub">${esc(c.condicao_agora)} · ${c.minima}° / ${c.maxima}° ·
          <span style="color:${c.chuva_pct >= 50 ? 'var(--accent2)' : 'inherit'}">☂ ${c.chuva_pct}%</span></div>
      </div>
      <div class="clima-ver">ver semana ›</div>
    </div>
    <div class="clima-pontos">${Array.from({ length: total }, (_, k) =>
      `<span class="${k === i ? 'ativo' : ''}" onclick="event.stopPropagation();centralClimaIr(${k})"></span>`).join('')}</div>`;
}

function mostrarCidade(i) {
  const cidades = estadoCentral.clima?.dados || [];
  const el = document.getElementById('clima-rodizio');
  if (!el || !cidades.length) return;
  rodizio.i = (i + cidades.length) % cidades.length;
  el.classList.remove('entrando');
  void el.offsetWidth;                       // reinicia a animação
  el.innerHTML = cartaoCidade(cidades[rodizio.i], cidades.length, rodizio.i);
  el.classList.add('entrando');
}

function iniciarRodizio() {
  clearInterval(rodizio.timer);
  rodizio.timer = setInterval(() => { if (!rodizio.pausado) mostrarCidade(rodizio.i + 1); }, 5000);
}

window.centralClimaIr = k => { mostrarCidade(k); iniciarRodizio(); };

window.centralSemana = async i => {
  const c = (estadoCentral.clima?.dados || [])[i];
  if (!c) return;
  const { abrirModal } = await import('../../investimento/components/investModais.js');
  abrirModal(`Clima da semana · ${c.local}`, c.semana ? `
    <div class="clima-semana">${c.semana.map((d, k) => `
      <div class="clima-dia ${k === 0 ? 'hoje' : ''}">
        <div class="clima-dia-nome">${k === 0 ? 'Hoje' : DIA(d.data)}</div>
        <div class="clima-dia-icone">${ICONE(d.codigo)}</div>
        <div class="clima-dia-cond">${esc(d.condicao)}</div>
        <div class="clima-dia-temp"><b>${d.maxima}°</b> <span>${d.minima}°</span></div>
        <div class="clima-dia-chuva" style="color:${d.chuva_pct >= 50 ? 'var(--accent2)' : '#a1a1aa'}">☂ ${d.chuva_pct}%</div>
        <div class="clima-dia-rec">${esc(d.recomendacao)}</div>
      </div>`).join('')}
    </div>
    <div class="central-sub" style="margin-top:8px;">Previsão Open-Meteo · ${esc(aviso(estadoCentral.clima).replace(/<[^>]+>/g, ''))}</div>`
    : '<div class="central-sub">Clique em "Atualizar agora" para buscar a previsão da semana.</div>');
};

async function carregarClima(forcar) {
  const el = document.getElementById('central-clima');
  try {
    const b = await getBloco('clima', forcar);
    estadoCentral.clima = b;
    document.getElementById('central-clima-aviso').innerHTML = aviso(b);
    if (!b.dados) { el.innerHTML = ''; return; }

    const cidades = b.dados;
    const maxChuva = Math.max(...cidades.map(c => c.chuva_pct));
    const maisChuvosa = cidades.find(c => c.chuva_pct === maxChuva);

    el.innerHTML = `
      <div class="clima-linha">
        <div id="clima-rodizio" class="clima-rodizio"></div>
        <div class="central-recomendacao">💡 ${esc(maisChuvosa.recomendacao)}
          <div class="central-sub">maior chance de chuva na região: ${maxChuva}% (${esc(maisChuvosa.local)})</div>
        </div>
      </div>`;
    const rod = document.getElementById('clima-rodizio');
    rod.addEventListener('mouseenter', () => rodizio.pausado = true);
    rod.addEventListener('mouseleave', () => rodizio.pausado = false);
    mostrarCidade(rodizio.i);
    iniciarRodizio();
  } catch (e) {
    el.innerHTML = `<div class="error-state">Erro ao carregar clima: ${esc(e.message)}</div>`;
  }
}

// ── Indicadores ──────────────────────────────────────────
async function carregarIndicadores(forcar) {
  const el = document.getElementById('central-indicadores');
  try {
    const b = await getBloco('indicadores', forcar);
    document.getElementById('central-indicadores-aviso').innerHTML = aviso(b);
    if (!b.dados) { el.innerHTML = ''; return; }

    el.innerHTML = b.dados.map(i => {
      if (i.erro) {
        return `<div class="metric-card"><div class="metric-label">${esc(i.nome)}</div>
          <div class="central-sub">indisponível</div></div>`;
      }
      const valor = i.unidade === 'R$' ? `R$ ${fmtNum(i.valor, 4)}`
                  : i.unidade === 'pts' ? `${fmtNum(i.valor, 0)}`
                  : `${fmtNum(i.valor)}${i.unidade.startsWith('%') ? '%' : ''}`;
      let variacao = '';
      if (i.variacao_pct != null) {
        const cor = i.variacao_pct >= 0 ? 'var(--positive)' : 'var(--negative)';
        variacao = `<span style="color:${cor}">${i.variacao_pct >= 0 ? '+' : ''}${fmtNum(i.variacao_pct)}% hoje</span>`;
      } else if (i.variacao) {
        variacao = `${i.variacao > 0 ? '▲' : '▼'} ${fmtNum(Math.abs(i.variacao), i.unidade === 'R$' ? 4 : 2)}`;
      }
      return `<div class="metric-card">
        <div class="metric-label">${esc(i.nome)}</div>
        <div class="metric-value">${valor}</div>
        <div class="central-sub">${i.unidade.includes('a.a.') ? 'ao ano · ' : ''}${esc(i.data || '')} ${variacao}</div>
      </div>`;
    }).join('');
  } catch (e) {
    el.innerHTML = `<div class="error-state">Erro ao carregar indicadores: ${esc(e.message)}</div>`;
  }
}

// ── IA: resumo do dia e explicação por categoria ─────────
export const SEM_CHAVE_HTML = `
  <div class="central-sub" style="line-height:1.6;">
    Para ativar o resumo explicado, crie o arquivo <code>.env</code> na pasta do projeto
    (use o <code>.env.example</code> como modelo) com a sua chave grátis do Gemini:
    <code>GEMINI_API_KEY=sua_chave</code>. Depois reinicie o dash.
  </div>`;

export function itensIA(itens) {
  if (!itens?.length) return '<div class="central-sub">A IA não achou nada com efeito prático para explicar agora.</div>';
  return itens.map(it => `
    <div class="central-ia-item">
      <div class="central-ia-titulo">${esc(it.titulo)}
        ${it.categoria ? `<span class="central-ia-cat">${esc(it.categoria)}</span>` : ''}</div>
      <div class="central-ia-linha"><b>O que aconteceu</b> ${esc(it.o_que_aconteceu)}</div>
      <div class="central-ia-interp">
        <div class="central-ia-linha"><b>Quem é afetado</b> ${esc(it.quem_e_afetado)}</div>
        <div class="central-ia-linha"><b>Impacto no dia a dia</b> ${esc(it.impacto)}</div>
        ${it.oportunidade ? `<div class="central-ia-linha"><b>Como se beneficiar</b> ${esc(it.oportunidade)}</div>` : ''}
      </div>
      <div class="central-sub">Fontes: ${it.fontes.map(f =>
        `<a class="central-fonte" href="${linkSeguro(f.link)}" target="_blank" rel="noopener noreferrer" title="${esc(f.titulo)}">${esc(f.fonte)}</a>`
      ).join(' · ')}</div>
    </div>`).join('') +
    '<div class="central-sub central-ia-nota">Fato em cima; o trecho com a barra lateral é interpretação da IA a partir das notícias, não recomendação de investimento.</div>';
}

// O resumo do dia é gerado em segundo plano ao abrir a Central, para o botão
// "Ver resumo do dia" já ter tudo pronto quando for clicado.
export async function carregarResumoIA(forcar) {
  const st = document.getElementById('central-resumo-status');
  if (st) st.textContent = 'preparando o resumo…';
  try {
    const b = await getBloco('resumo-ia', forcar);
    estadoCentral.resumo = b;
    if (st) st.textContent = b.sem_chave ? 'sem chave da IA'
      : b.dados ? `pronto · ${hora(b.coletado_em)}` : 'a IA não respondeu';
    return b;
  } catch (e) {
    if (st) st.textContent = 'erro no resumo';
    estadoCentral.resumo = { erro: e.message };
    return estadoCentral.resumo;
  }
}

const explicacoes = {};   // categoria → resposta já carregada nesta sessão

function desenharExplicacao() {
  const el = document.getElementById('central-explicacao');
  const nome = (noticiasCache?.dados?.categorias || []).find(c => c.id === categoriaAtiva)?.nome || '';
  const e = explicacoes[categoriaAtiva];
  if (categoriaAtiva === 'destaques') { el.innerHTML = ''; return; }   // destaques já tem o resumo do dia
  if (!e) {
    el.innerHTML = `<button class="central-explicar" onclick="centralExplicar()">✨ Explicar ${esc(nome)}</button>`;
    return;
  }
  if (e.carregando) { el.innerHTML = '<div class="loading"><span class="spinner"></span>explicando…</div>'; return; }
  if (e.sem_chave)  { el.innerHTML = SEM_CHAVE_HTML; return; }
  if (!e.dados)     { el.innerHTML = `<div class="error-state">A IA não respondeu: ${esc(e.erro)}</div>`; return; }
  el.innerHTML = `<div class="central-explicacao-box">${itensIA(e.dados.itens)}
    <button class="central-link-btn" onclick="centralExplicar(true)">explicar de novo</button></div>`;
}

window.centralExplicar = async (forcar = false) => {
  const cat = categoriaAtiva;
  explicacoes[cat] = { carregando: true };
  desenharExplicacao();
  try {
    const r = await fetch(`${API}/central/explicar?categoria=${encodeURIComponent(cat)}${forcar ? '&atualizar=1' : ''}`);
    explicacoes[cat] = r.ok ? await r.json() : { erro: `HTTP ${r.status}` };
  } catch (e) {
    explicacoes[cat] = { erro: e.message };
  }
  if (cat === categoriaAtiva) desenharExplicacao();
};


// ── Notícias ─────────────────────────────────────────────
let mostrarOcultas = false;

function itemNoticia(n, sub = false) {
  return `
    <div class="central-noticia ${sub ? 'central-noticia-sub' : ''}">
      <a href="${linkSeguro(n.link)}" target="_blank" rel="noopener noreferrer">
        <div class="central-noticia-titulo">${sub ? '↳ ' : ''}${esc(n.titulo)}</div>
        ${n.resumo && !sub ? `<div class="central-noticia-resumo">${esc(n.resumo)}</div>` : ''}
        <div class="central-sub">${n.local ? `<span class="central-local">📍 ${esc(n.local)}</span> · ` : ''}${n.categoria ? `${esc(n.categoria)} · ` : ''}${esc(n.fonte)} · ${hora(n.publicado)}</div>
      </a>
      <button class="central-rejeitar" title="Não me interessa: oculta esta e as parecidas"
              data-link="${esc(n.link)}" data-titulo="${esc(n.titulo)}"
              onclick="centralRejeitar(this)">✕</button>
    </div>
    ${(n.relacionadas || []).map(r => itemNoticia(r, true)).join('')}`;
}

function desenharNoticias() {
  const el   = document.getElementById('central-noticias');
  const tabs = document.getElementById('central-categorias');
  const cats = noticiasCache?.dados?.categorias || [];

  tabs.innerHTML = cats.map(c => `
    <button class="central-chip ${c.id === categoriaAtiva ? 'ativo' : ''}"
            onclick="centralCategoria('${c.id}')">${esc(c.nome)} <span>${c.noticias.length}</span></button>`).join('');

  const cat = cats.find(c => c.id === categoriaAtiva) || cats[0];
  if (!cat) { el.innerHTML = ''; return; }

  const lista = cat.noticias.length
    ? cat.noticias.map(n => itemNoticia(n)).join('')
    : '<div class="central-sub" style="padding:12px 0;">Nenhuma notícia nesta categoria agora.</div>';

  const ocultas = cat.ocultas || [];
  const rodape = ocultas.length ? `
    <button class="central-ver-ocultas" onclick="centralToggleOcultas()">
      ${mostrarOcultas ? '▾' : '▸'} ${ocultas.length} ocultada${ocultas.length > 1 ? 's' : ''} pelo filtro
    </button>
    ${mostrarOcultas ? `<div class="central-ocultas">${ocultas.map(o => `
      <div class="central-oculta">
        <a href="${linkSeguro(o.link)}" target="_blank" rel="noopener noreferrer">${esc(o.titulo)}</a>
        <div class="central-sub">${esc(o.motivo)}
          ${o.motivo.startsWith('você marcou')
            ? ` · <button class="central-link-btn" data-link="${esc(o.link)}" onclick="centralRestaurar(this)">mostrar de novo</button>`
            : ''}
        </div>
      </div>`).join('')}</div>` : ''}` : '';

  el.innerHTML = lista + rodape;
  desenharExplicacao();
}

async function postar(rota, corpo) {
  const r = await fetch(`${API}/central/noticias/${rota}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo)
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
}

window.centralRejeitar = async btn => {
  btn.closest('.central-noticia').style.opacity = '0.3';
  try {
    await postar('rejeitar', { link: btn.dataset.link, titulo: btn.dataset.titulo });
    await carregarNoticias(false);
  } catch (e) { btn.closest('.central-noticia').style.opacity = '1'; alertaErro(e); }
};

window.centralRestaurar = async btn => {
  try {
    await postar('restaurar', { link: btn.dataset.link });
    await carregarNoticias(false);
  } catch (e) { alertaErro(e); }
};

window.centralToggleOcultas = () => { mostrarOcultas = !mostrarOcultas; desenharNoticias(); };

function alertaErro(e) {
  document.getElementById('central-noticias-aviso').innerHTML =
    `<span class="central-erro">não foi possível salvar: ${esc(e.message)}</span>`;
}

async function carregarNoticias(forcar) {
  const el = document.getElementById('central-noticias');
  try {
    noticiasCache = await getBloco('noticias', forcar);
    document.getElementById('central-noticias-aviso').innerHTML = aviso(noticiasCache);
    desenharNoticias();

    const falhas = noticiasCache.dados?.falhas || [];
    document.getElementById('central-falhas').innerHTML = falhas.length
      ? `<div class="right-section-label" style="margin-top:10px;">Fontes que falharam</div>` +
        falhas.map(f => `<div class="central-sub" title="${esc(f.erro)}">• ${esc(f.fonte)}</div>`).join('')
      : '';
  } catch (e) {
    el.innerHTML = `<div class="error-state">Erro ao carregar notícias: ${esc(e.message)}</div>`;
  }
}

// ── Seus ativos nas notícias ─────────────────────────────
export async function carregarMeusAtivos() {
  const el = document.getElementById('central-ativos');
  try {
    const r = await fetch(`${API}/central/meus-ativos`);
    const d = await r.json();
    estadoCentral.ativos = d;
    if (d.erro && !d.ativos?.length) { el.innerHTML = `<div class="central-sub">indisponível: ${esc(d.erro)}</div>`; return; }
    const com = d.ativos.filter(a => a.noticias.length);
    const sem = d.ativos.filter(a => !a.noticias.length).map(a => a.ticker);
    el.innerHTML = (com.length ? com.map(a => `
        <div class="central-ativo">
          <span class="central-ativo-ticker">${esc(a.ticker)}</span>
          <div style="flex:1;min-width:0;">${a.noticias.map(n => `
            <a class="central-ativo-noticia" href="${linkSeguro(n.link)}" target="_blank" rel="noopener noreferrer">
              ${esc(n.titulo)} <span class="central-sub">· ${esc(n.fonte)} · ${hora(n.publicado)}</span></a>`).join('')}
          </div>
        </div>`).join('')
      : '<div class="central-sub">Nenhuma notícia sobre os seus ativos nos jornais de hoje.</div>')
      + (sem.length && com.length ? `<div class="central-sub" style="margin-top:6px;">Sem notícias hoje: ${esc(sem.join(', '))}</div>` : '');
  } catch (e) {
    el.innerHTML = `<div class="central-sub">indisponível: ${esc(e.message)}</div>`;
  }
}

// ── Entrada ──────────────────────────────────────────────
export function carregarTudoCentral(forcar = false) {
  carregarSaudacao();
  carregarClima(forcar);
  carregarIndicadores(forcar);
  // o resumo da IA usa as notícias já coletadas: espera elas chegarem
  carregarNoticias(forcar).then(() => { carregarResumoIA(false); carregarMeusAtivos(); });
}

window.centralCategoria = id => { categoriaAtiva = id; mostrarOcultas = false; desenharNoticias(); };
window.centralAtualizar = () => carregarTudoCentral(true);
