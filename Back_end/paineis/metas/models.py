# ═══════════════════════════════════════════
#  METAS — Models
# ═══════════════════════════════════════════
from dataclasses import dataclass, field
from datetime import date
from typing import Optional
import uuid

# Quanto o peso cresce por dia, da criação até o prazo
BONUS_DIARIO = 0.01


@dataclass
class Objetivo:
    nome:           str
    custo:          Optional[float] = None      # None = objetivo sem valor (só concluído ou não)
    painel:         str   = "pessoal"           # 'pessoal' | 'investimentos' | 'negocios'
    moeda:          str   = "BRL"
    peso:           float = 1.0                 # peso base (decimal)
    prazo:          Optional[str] = None        # 'YYYY-MM-DD' (opcional)
    data_criacao:   str   = field(default_factory=lambda: str(date.today()))
    id:             str   = field(default_factory=lambda: str(uuid.uuid4())[:8])
    em_foco:        bool  = False
    concluido:      bool  = False
    data_conclusao: Optional[str] = None

    @property
    def tem_valor(self) -> bool:
        """False para objetivos sem custo: contam só como concluído ou não."""
        return self.custo is not None and self.custo > 0

    def peso_efetivo(self, hoje: Optional[date] = None) -> float:
        """
        Peso base + 0,01 por dia decorrido desde a criação.
        - Para de crescer no prazo (não passa do valor atingido na data limite).
        - Para de crescer na data de conclusão, se o objetivo foi concluído.
        - Sem prazo, o peso é sempre o peso base.
        """
        if not self.prazo:
            return round(self.peso, 2)

        hoje       = hoje or date.today()
        criacao    = date.fromisoformat(self.data_criacao)
        referencia = min(hoje, date.fromisoformat(self.prazo))

        if self.concluido and self.data_conclusao:
            referencia = min(referencia, date.fromisoformat(self.data_conclusao))

        dias = max((referencia - criacao).days, 0)
        return round(self.peso + BONUS_DIARIO * dias, 2)

    def dias_restantes(self, hoje: Optional[date] = None) -> Optional[int]:
        """Dias até o prazo (negativo se já venceu). None se não há prazo."""
        if not self.prazo:
            return None
        hoje = hoje or date.today()
        return (date.fromisoformat(self.prazo) - hoje).days

    def to_dict(self) -> dict:
        return {
            "id":             self.id,
            "nome":           self.nome,
            "custo":          self.custo,
            "painel":         self.painel,
            "moeda":          self.moeda,
            "peso":           self.peso,
            "prazo":          self.prazo,
            "data_criacao":   self.data_criacao,
            "em_foco":        self.em_foco,
            "concluido":      self.concluido,
            "data_conclusao": self.data_conclusao,
        }

    @staticmethod
    def from_dict(d: dict) -> "Objetivo":
        return Objetivo(
            id             = d.get("id", str(uuid.uuid4())[:8]),
            nome           = d["nome"],
            custo          = float(d["custo"]) if d.get("custo") else None,
            painel         = d.get("painel", "pessoal"),
            moeda          = d.get("moeda", "BRL"),
            peso           = float(d.get("peso", 1)),
            prazo          = d.get("prazo") or None,
            data_criacao   = d.get("data_criacao") or str(date.today()),
            em_foco        = d.get("em_foco", False),
            concluido      = d.get("concluido", False),
            data_conclusao = d.get("data_conclusao"),
        )