// ═══════════════════════════════════════════
//  COMPONENT — CARTEIRA DETALHADA
//  Tabela: ativo | investido | preço | rentabilidade | dividendo
// ═══════════════════════════════════════════
import { fetchCarteiraDetalhada } from '../services/investService.js';

const fmtBRL = v => v != null
  ? 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  : '—';

const fmtPct = v => v != null ? Number(v).toFixed(2) + '%' : '—';

export async function carregarCarteiraDetalhada() {
  const container = document.getElementById('carteira-detalhada');
  if (!container) return;

  container.innerHTML = '<div class="loading"><span class="spinner"></span>buscando cotações…</div>';

  try {
    const dados = await fetchCarteiraDetalhada();

    if (!dados.length) {
      container.innerHTML = '<div class="error-state">Nenhum ativo encontrado.</div>';
      return;
    }

    const linhas = dados.map(d => {
      if (d.erro) {
        return `<tr>
          <td><strong>${d.codigo}</strong></td>
          <td colspan="6" style="color:var(--negative);font-size:11px;">${d.erro}</td>
        </tr>`;
      }

      const rentCor = d.rentabilidade_pct >= 0 ? 'var(--positive)' : 'var(--negative)';
      const varCor  = d.variacao_dia_pct  >= 0 ? 'var(--positive)' : 'var(--negative)';

      return `<tr>
        <td><strong style="color:var(--accent)">${d.codigo}</strong></td>
        <td>${fmtBRL(d.valor_investido)}</td>
        <td>${fmtBRL(d.preco_atual)} <span style="color:${varCor};font-size:10px;">${fmtPct(d.variacao_dia_pct)}</span></td>
        <td>${fmtBRL(d.valor_atual)}</td>
        <td style="color:${rentCor}">${fmtPct(d.rentabilidade_pct)}</td>
        <td>${fmtBRL(d.ultimo_dividendo)} <span style="color:var(--text-muted);font-size:10px;">${d.data_dividendo ?? ''}</span></td>
        <td style="color:var(--warn)">${fmtPct(d.dy_mensal)}</td>
      </tr>`;
    }).join('');

    container.innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:12px;">
        <thead>
          <tr style="color:var(--text-muted);text-transform:uppercase;font-size:10px;letter-spacing:0.06em;">
            <th style="padding:8px 6px;text-align:left;">Ativo</th>
            <th style="padding:8px 6px;text-align:left;">Investido</th>
            <th style="padding:8px 6px;text-align:left;">Preço atual</th>
            <th style="padding:8px 6px;text-align:left;">Valor atual</th>
            <th style="padding:8px 6px;text-align:left;">Rentab.</th>
            <th style="padding:8px 6px;text-align:left;">Último div.</th>
            <th style="padding:8px 6px;text-align:left;">DY mensal</th>
          </tr>
        </thead>
        <tbody style="color:var(--text);">
          ${linhas}
        </tbody>
      </table>`;

  } catch (e) {
    container.innerHTML = `<div class="error-state">Erro ao carregar carteira: ${e.message}</div>`;
  }
}