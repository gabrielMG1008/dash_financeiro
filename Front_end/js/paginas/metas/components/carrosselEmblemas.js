// ═══════════════════════════════════════════
//  COMPONENT — CARROSSEL DE EMBLEMAS (Metas)
//  Mostra objetivos concluídos passando automaticamente
// ═══════════════════════════════════════════
import { fetchResumoMetas } from '../services/metasServices.js';

let intervaloCarrossel = null;
let indiceAtual = 0;

export async function carregarCarrosselEmblemas() {
  const container = document.getElementById('metas-emblemas');
  if (!container) return;

  try {
    const dados = await fetchResumoMetas();
    const concluidos = dados.concluidos ?? [];

    if (intervaloCarrossel) clearInterval(intervaloCarrossel);

    if (!concluidos.length) {
      container.innerHTML = `
        <div style="text-align:center;padding:20px;color:var(--text-dim);font-size:12px;">
          Nenhum objetivo concluído ainda. Complete um objetivo para ganhar seu primeiro emblema! 🏆
        </div>`;
      return;
    }

    indiceAtual = 0;
    renderizarEmblema(container, concluidos);

    // Passa automaticamente a cada 3 segundos se houver mais de um
    if (concluidos.length > 1) {
      intervaloCarrossel = setInterval(() => {
        indiceAtual = (indiceAtual + 1) % concluidos.length;
        renderizarEmblema(container, concluidos);
      }, 3000);
    }

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro: ${e.message}</div>`;
  }
}

function renderizarEmblema(container, concluidos) {
  const obj = concluidos[indiceAtual];

  container.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:center;gap:16px;padding:14px;background:var(--bg-card2);border-radius:16px;transition:opacity 0.4s ease;">
      <div style="font-size:32px;">🏆</div>
      <div>
        <div style="font-size:14px;font-weight:600;color:var(--text);">${obj.nome}</div>
        <div style="font-size:10px;color:var(--text-dim);">concluído em ${obj.data_conclusao}</div>
      </div>
      ${concluidos.length > 1 ? `
        <div style="margin-left:auto;display:flex;gap:4px;">
          ${concluidos.map((_, i) => `
            <span style="width:6px;height:6px;border-radius:50%;background:${i === indiceAtual ? 'var(--accent)' : 'var(--bg-card)'};"></span>
          `).join('')}
        </div>` : ''}
    </div>`;
}