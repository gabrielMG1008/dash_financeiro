// ═══════════════════════════════════════════
//  PÁGINA — CENTRAL DE INTELIGÊNCIA (fase 1)
//  Clima da região, indicadores do dia e
//  manchetes por categoria, com link da fonte.
// ═══════════════════════════════════════════
import { API } from '../../../config/api.js';

let categoriaAtiva = 'destaques';
let noticiasCache  = null;

// Texto vindo de feeds externos: sempre escapado antes de ir para o HTML
const esc = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const linkSeguro = u => /^https?:\/\//i.test(u || '') ? esc(u) : '#';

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

// ── Clima ────────────────────────────────────────────────
async function carregarClima(forcar) {
  const el = document.getElementById('central-clima');
  try {
    const b = await getBloco('clima', forcar);
    document.getElementById('central-clima-aviso').innerHTML = aviso(b);
    if (!b.dados) { el.innerHTML = ''; return; }

    const cidades = b.dados;
    // Resumo da região: o pior caso é o que importa para sair de casa
    const maxChuva = Math.max(...cidades.map(c => c.chuva_pct));
    const maisChuvosa = cidades.find(c => c.chuva_pct === maxChuva);
    const principal = cidades[0];

    el.innerHTML = `
      <div class="central-clima-destaque">
        <div>
          <div class="central-temp">${principal.temperatura}°</div>
          <div class="central-sub">${esc(principal.local)} · ${esc(principal.condicao_agora)} · sensação ${principal.sensacao}°</div>
        </div>
        <div class="central-recomendacao">💡 ${esc(maisChuvosa.recomendacao)}
          <div class="central-sub">maior chance de chuva na região: ${maxChuva}% (${esc(maisChuvosa.local)})</div>
        </div>
      </div>
      <div class="central-clima-grid">
        ${cidades.map(c => `
          <div class="central-cidade">
            <div class="central-cidade-nome">${esc(c.local)}</div>
            <div class="central-cidade-temp">${c.temperatura}°</div>
            <div class="central-sub">${c.minima}° / ${c.maxima}°</div>
            <div class="central-sub" style="color:${c.chuva_pct >= 50 ? 'var(--accent2)' : 'var(--text-muted)'}">☂ ${c.chuva_pct}%</div>
          </div>`).join('')}
      </div>`;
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

// ── Notícias ─────────────────────────────────────────────
function desenharNoticias() {
  const el   = document.getElementById('central-noticias');
  const tabs = document.getElementById('central-categorias');
  const cats = noticiasCache?.dados?.categorias || [];

  tabs.innerHTML = cats.map(c => `
    <button class="central-chip ${c.id === categoriaAtiva ? 'ativo' : ''}"
            onclick="centralCategoria('${c.id}')">${esc(c.nome)} <span>${c.noticias.length}</span></button>`).join('');

  const cat = cats.find(c => c.id === categoriaAtiva) || cats[0];
  if (!cat || !cat.noticias.length) {
    el.innerHTML = '<div class="central-sub" style="padding:12px 0;">Nenhuma notícia nesta categoria agora.</div>';
    return;
  }

  el.innerHTML = cat.noticias.map(n => `
    <a class="central-noticia" href="${linkSeguro(n.link)}" target="_blank" rel="noopener noreferrer">
      <div class="central-noticia-titulo">${esc(n.titulo)}</div>
      ${n.resumo ? `<div class="central-noticia-resumo">${esc(n.resumo)}</div>` : ''}
      <div class="central-sub">${esc(n.fonte)} · ${hora(n.publicado)}</div>
    </a>`).join('');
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

// ── Entrada ──────────────────────────────────────────────
export function carregarTudoCentral(forcar = false) {
  carregarSaudacao();
  carregarClima(forcar);
  carregarIndicadores(forcar);
  carregarNoticias(forcar);
}

window.centralCategoria = id => { categoriaAtiva = id; desenharNoticias(); };
window.centralAtualizar = () => carregarTudoCentral(true);
