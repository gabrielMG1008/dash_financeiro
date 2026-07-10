// ═══════════════════════════════════════════
//  PAGE — METAS
// ═══════════════════════════════════════════
import { carregarBarrasProgresso } from '../components/barrasProgresso.js';
import { carregarFocoAtual }       from '../components/focoAtual.js';
import { carregarCarrosselEmblemas } from '../components/carrosselEmblemas.js';
import {
  abrirModalObjetivos,
  fecharModalObjetivos,
  metasCriarObjetivo,
  metasDefinirFoco,
  metasConcluir,
  metasDeletar
} from '../components/modalObjetivos.js';

export function carregarTudoMetas() {
  carregarBarrasProgresso();
  carregarFocoAtual();
  carregarCarrosselEmblemas();
}

// Expõe no window para uso via onclick no HTML
window.abrirModalObjetivos  = abrirModalObjetivos;
window.fecharModalObjetivos = fecharModalObjetivos;
window.metasCriarObjetivo   = metasCriarObjetivo;
window.metasDefinirFoco     = metasDefinirFoco;
window.metasConcluir        = metasConcluir;
window.metasDeletar         = metasDeletar;