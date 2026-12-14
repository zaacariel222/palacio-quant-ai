"""DARWIN (26) — Evolução de estratégias. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): evoluir estratégias por seleção, mutação
e cruzamento de parâmetros, sempre com seleção fora da amostra.

Guardrails (desenho):
- A seleção usa APENAS o desempenho em treino. O conjunto de teste
  (holdout) é avaliado só no fim, para reporte — nunca para escolher
  quem sobrevive. Selecionar pelo teste é sobreajuste (H12).
- Candidatos que só vencem numa janela são eliminados: a aptidão de
  treino é a média sobre todas as janelas de treino fornecidas.
- Teto de gerações e de tamanho de população; nenhuma estratégia evoluída
  vai para produção sem o veredito do VALIDATOR (30) e sem aprovação
  humana (LOSS_INVESTIGATION.md §7.8).
- Determinístico para a mesma seed (random.Random(seed)).

Genoma: dict de parâmetros numéricos, ex.:
    {"sma_fast": 10, "sma_slow": 30, "rsi_period": 14}
com ``param_ranges`` = {"sma_fast": (5, 20), ...} (min, max inclusivos).
A função de aptidão é fornecida pelo chamador:
    fitness_fn(candidate_params, data_window) -> float
onde ``data_window`` é uma janela de dados (ex.: lista de preços).
DARWIN não conhece nenhuma estratégia concreta: só evolui genomas.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

MAX_GENERATIONS = 50
MAX_POPULATION = 100


@dataclass
class Candidate:
    params: dict
    fitness_train: float | None = None
    fitness_test: float | None = None
    lineage: str = "inicial"
    generation: int = 0


@dataclass
class EvolutionResult:
    best: Candidate
    generations: list[dict]  # por geração: best_train, mean_train, diversity
    population_final: list[Candidate]
    n_generations: int
    test_evaluated: bool = False


def _validate_ranges(param_ranges: dict) -> None:
    if not isinstance(param_ranges, dict) or not param_ranges:
        raise ValueError("param_ranges deve ser um dict não vazio")
    for name, bounds in param_ranges.items():
        if not isinstance(bounds, (tuple, list)) or len(bounds) != 2:
            raise ValueError(f"param_ranges[{name!r}] deve ser (min, max)")
        lo, hi = bounds
        if not (isinstance(lo, (int, float)) and isinstance(hi, (int, float))):
            raise ValueError(f"param_ranges[{name!r}] deve ser numérico")
        if lo >= hi:
            raise ValueError(f"param_ranges[{name!r}]: min deve ser < max")


def _random_genome(rng: random.Random, param_ranges: dict) -> dict:
    genome = {}
    for name, (lo, hi) in param_ranges.items():
        if isinstance(lo, int) and isinstance(hi, int):
            genome[name] = rng.randint(lo, hi)
        else:
            genome[name] = round(rng.uniform(lo, hi), 4)
    return genome


def _mutate(rng: random.Random, genome: dict, param_ranges: dict,
            rate: float) -> dict:
    child = dict(genome)
    for name, (lo, hi) in param_ranges.items():
        if rng.random() < rate:
            if isinstance(lo, int) and isinstance(hi, int):
                step = max(1, int(round((hi - lo) * 0.1)))
                child[name] = min(hi, max(lo, child[name] + rng.randint(-step, step)))
            else:
                span = hi - lo
                child[name] = round(
                    min(hi, max(lo, child[name] + rng.gauss(0, span * 0.1))), 4)
    return child


def _crossover(rng: random.Random, a: dict, b: dict) -> dict:
    child = {}
    for name in a:
        if rng.random() < 0.5:
            child[name] = a[name]
        else:
            child[name] = b[name]
        # cruzamento aritmético ocasional para parâmetros contínuos
        if isinstance(a[name], float) and rng.random() < 0.3:
            child[name] = round((a[name] + b[name]) / 2.0, 4)
    return child


def evolve(param_ranges: dict, fitness_fn, train_windows: list,
           n_generations: int = 10, population_size: int = 20,
           mutation_rate: float = 0.2, seed: int = 42,
           test_windows: list | None = None) -> EvolutionResult:
    """Evolui uma população de genomas.

    ``fitness_fn(params, window) -> float``: quanto maior, melhor.
    ``train_windows``: janelas de treino; a aptidão de treino é a média
    sobre todas elas. ``test_windows`` (opcional): avaliado APENAS no
    fim, sobre o melhor candidato — nunca usado na seleção.
    """
    _validate_ranges(param_ranges)
    if not callable(fitness_fn):
        raise ValueError("fitness_fn deve ser chamável")
    if not train_windows:
        raise ValueError("train_windows não pode ser vazio")
    if not 1 <= n_generations <= MAX_GENERATIONS:
        raise ValueError(f"n_generations deve estar entre 1 e {MAX_GENERATIONS}")
    if not 4 <= population_size <= MAX_POPULATION:
        raise ValueError(f"population_size deve estar entre 4 e {MAX_POPULATION}")
    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate deve estar entre 0 e 1")

    rng = random.Random(seed)

    def fitness_train(params: dict) -> float:
        vals = [fitness_fn(params, w) for w in train_windows]
        return sum(vals) / len(vals)

    population = [
        Candidate(params=_random_genome(rng, param_ranges),
                  lineage="inicial", generation=0)
        for _ in range(population_size)
    ]
    history: list[dict] = []
    for gen in range(1, n_generations + 1):
        for c in population:
            if c.fitness_train is None:
                c.fitness_train = fitness_train(c.params)
        population.sort(key=lambda c: c.fitness_train, reverse=True)
        best = population[0]
        distinct = len({tuple(sorted(c.params.items())) for c in population})
        history.append({
            "generation": gen,
            "best_train": best.fitness_train,
            "mean_train": sum(c.fitness_train for c in population) / len(population),
            "diversity": distinct / len(population),
            "best_params": dict(best.params),
        })
        if gen == n_generations:
            break
        # Seleção: elite (top 25%) + torneio para o resto.
        elite_n = max(2, population_size // 4)
        elite = population[:elite_n]
        offspring: list[Candidate] = [
            Candidate(params=dict(c.params), fitness_train=c.fitness_train,
                      lineage=c.lineage, generation=gen) for c in elite
        ]
        while len(offspring) < population_size:
            p1 = rng.choice(elite)
            p2 = rng.choice(elite)
            child_params = _crossover(rng, p1.params, p2.params)
            child_params = _mutate(rng, child_params, param_ranges, mutation_rate)
            lineage = f"g{gen}:{p1.lineage}+{p2.lineage}"
            offspring.append(Candidate(params=child_params, lineage=lineage,
                                       generation=gen))
        population = offspring

    population.sort(key=lambda c: c.fitness_train, reverse=True)
    best = population[0]
    test_evaluated = False
    if test_windows:
        vals = [fitness_fn(best.params, w) for w in test_windows]
        best.fitness_test = sum(vals) / len(vals)
        test_evaluated = True
    return EvolutionResult(
        best=best,
        generations=history,
        population_final=population,
        n_generations=n_generations,
        test_evaluated=test_evaluated,
    )
