import csv
from dataclasses import dataclass
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


@dataclass(frozen=True)
class Entrega:
    id: str
    cliente: str
    inicio: int
    fim: int

    @property
    def duracao(self) -> int:
        return self.fim - self.inicio


def formatar_horario(minutos: int, hora_base: int = 8) -> str:
    total_minutos = hora_base * 60 + minutos
    horas, mins = divmod(total_minutos, 60)
    return f"{horas:02d}h{mins:02d}"


def ler_entregas_csv(caminho: str | Path) -> list[Entrega]:
    entregas: list[Entrega] = []
    with open(caminho, mode="r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            entregas.append(
                Entrega(
                    id=linha["id"].strip(),
                    cliente=linha["cliente"].strip(),
                    inicio=int(linha["inicio"]),
                    fim=int(linha["fim"]),
                )
            )
    return entregas


def interval_scheduling_guloso(
    entregas: list[Entrega],
) -> tuple[list[Entrega], list[tuple[Entrega, list[str]]]]:
    """
    Seleciona o maior número possível de entregas sem sobreposição
    usando a estratégia gulosa de término mais cedo (Earliest Finish Time).
    Intervalos são tratados como semiabertos [inicio, fim): uma entrega que
    termina às 13h30 (330) não conflita com outra que começa às 13h30 (330).
    """
    ordenadas = sorted(entregas, key=lambda e: (e.fim, e.inicio))

    selecionadas: list[Entrega] = []
    descartadas: list[tuple[Entrega, list[str]]] = []
    ultimo_fim = -1

    for entrega in ordenadas:
        if entrega.inicio >= ultimo_fim:
            selecionadas.append(entrega)
            ultimo_fim = entrega.fim
        else:
            conflitos = [
                s.id
                for s in selecionadas
                if entrega.inicio < s.fim and entrega.fim > s.inicio
            ]
            descartadas.append((entrega, conflitos))

    # Por construção (não sobrepostas e ordenadas por término), já estão em ordem cronológica
    return selecionadas, descartadas


def gerar_gantt(
    todas: list[Entrega],
    selecionadas: list[Entrega],
    saida: str = "gantt_entregas.png",
) -> None:
    ids_selecionados = {e.id for e in selecionadas}
    entregas_plot = list(reversed(todas))  # E1 no topo

    fig, ax = plt.subplots(figsize=(10, 5))

    for idx, e in enumerate(entregas_plot):
        eh_selecionada = e.id in ids_selecionados
        cor = "#2E8B57" if eh_selecionada else "#D9534F"
        alpha = 0.9 if eh_selecionada else 0.45
        hatch = None if eh_selecionada else "//"

        ax.barh(
            idx,
            e.duracao,
            left=e.inicio,
            height=0.55,
            color=cor,
            alpha=alpha,
            edgecolor="#222222",
            hatch=hatch,
        )

        rotulo = f"{formatar_horario(e.inicio)}–{formatar_horario(e.fim)}"
        # Posiciona o texto fora da barra se a entrega for curta (< 55 min)
        if e.duracao >= 55:
            ax.text(
                e.inicio + e.duracao / 2, idx, rotulo,
                va="center", ha="center",
                color="white" if eh_selecionada else "#222222",
                fontsize=8.5, fontweight="bold",
            )
        else:
            ax.text(
                e.fim + 6, idx, rotulo,
                va="center", ha="left",
                color="#222222", fontsize=8.5, fontweight="bold",
            )

    ax.set_yticks(range(len(entregas_plot)))
    ax.set_yticklabels([f"{e.id} ({e.cliente})" for e in entregas_plot])

    max_fim = max(e.fim for e in todas)
    ticks = list(range(0, max_fim + 60, 60))
    ax.set_xticks(ticks)
    ax.set_xticklabels([formatar_horario(t) for t in ticks])

    ax.set_xlabel("Horário do Turno (minutos a partir das 08h00)")
    ax.set_title("MidWest Logistics — Agenda Ótima de Entregas (Interval Scheduling)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    legenda = [
        mpatches.Patch(facecolor="#2E8B57", edgecolor="#222222", label="Selecionada"),
        mpatches.Patch(
            facecolor="#D9534F",
            alpha=0.45,
            edgecolor="#222222",
            hatch="//",
            label="Descartada (conflito)",
        ),
    ]
    ax.set_xlim(-10, max_fim + 65)
    ax.legend(handles=legenda, loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=2, frameon=False)

    plt.tight_layout()
    plt.savefig(saida, dpi=200)
    plt.close()


def exibir_relatorio(
    selecionadas: list[Entrega],
    descartadas: list[tuple[Entrega, list[str]]],
) -> None:
    print("=== AGENDA FINAL SELECIONADA (ORDEM CRONOLÓGICA) ===")
    for e in selecionadas:
        print(
            f"  [OK] {e.id} | {e.cliente:<16} | "
            f"{formatar_horario(e.inicio)} - {formatar_horario(e.fim)} "
            f"({e.inicio:>3} a {e.fim:>3} min)"
        )

    print(f"\nQuantidade máxima de entregas selecionadas: {len(selecionadas)}")

    print("\n=== ENTREGAS DESCARTADAS POR CONFLITO ===")
    for e, conflitos in descartadas:
        print(
            f"  [X]  {e.id} | {e.cliente:<16} | "
            f"{formatar_horario(e.inicio)} - {formatar_horario(e.fim)} "
            f"| Conflito com: {', '.join(conflitos)}"
        )


if __name__ == "__main__":
    entregas = ler_entregas_csv("entregas.csv")
    selecionadas, descartadas = interval_scheduling_guloso(entregas)
    exibir_relatorio(selecionadas, descartadas)
    gerar_gantt(entregas, selecionadas)
    print("\nGráfico de Gantt salvo em: gantt_entregas.png")