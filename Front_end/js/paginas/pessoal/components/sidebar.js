// ═══════════════════════════════════════════
//  COMPONENT — SIDEBAR (navegação de tabs)
// ═══════════════════════════════════════════

const TABS = ['central', 'metas', 'pessoal', 'negocios', 'investimentos'];

export function switchTab(tab) {
  // ── Troca o conteúdo principal ──
  TABS.forEach(t => {
    document.getElementById('tab-' + t).style.display = (t === tab) ? 'block' : 'none';
  });

  // ── Marca botão ativo ──
  document.querySelectorAll('.nav-btn').forEach((btn, i) => {
    btn.classList.toggle('active', TABS[i] === tab);
  });

  // ── Troca o painel direito ──
  const rightPessoal       = document.getElementById('right-pessoal');
  const rightInvestimentos = document.getElementById('right-investimentos');
  if (rightPessoal)       rightPessoal.style.display       = tab === 'pessoal'       ? 'block' : 'none';
  if (rightInvestimentos) rightInvestimentos.style.display  = tab === 'investimentos' ? 'block' : 'none';
  const rightCentral = document.getElementById('right-central');
  if (rightCentral) rightCentral.style.display = tab === 'central' ? 'block' : 'none';

  // ── Carrega dados ao entrar na tab ──
  if (tab === 'investimentos') {
    window.carregarTudoInvest?.();
    window.carregarBolaDeNeveAside?.();
    window.carregarReservaAside?.();

    fetch('http://127.0.0.1:5000/financeiro/analise')
      .then(r => r.json())
      .then(d => {
        const el = document.getElementById('invest-reserva-val');
        if (el && d.reserva_seguranca != null) {
          el.textContent = 'R$ ' + Number(d.reserva_seguranca).toLocaleString('pt-BR', {
            minimumFractionDigits: 2, maximumFractionDigits: 2
          });
        }
      })
      .catch(() => {});
  }

    if (tab === 'central') {
    window.carregarTudoCentral?.();
  }

    if (tab === 'metas') {
    window.carregarTudoMetas?.();
  }

  if (tab === 'pessoal') {
    window.carregarTudo?.();
  }
}

