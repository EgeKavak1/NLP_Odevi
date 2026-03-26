"""
Bolum 2: Strateji Implementasyonlari
S1 Solo, S1+ Self-Refinement, S3 Sequential Chain, S4 Hierarchical, S5 Debate, S6 Majority Voting
"""

import time
import random
from dataclasses import dataclass
from agent import Agent


@dataclass
class OrchestratorResult:
    strategy:     str
    task:         str
    final_answer: str
    agent_logs:   list
    total_tokens: int
    elapsed_time: float
    agent_count:  int = 1


def run_solo(agent, task):
    t0 = time.time()
    response = agent.respond(task)
    tokens = sum(m.tokens for m in agent.get_log())
    logs = [{"agent": agent.name, "role": agent.role, "round": 1, "message": response}]
    return OrchestratorResult(
        strategy="solo", task=task, final_answer=response,
        agent_logs=logs, total_tokens=tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=1,
    )


def run_solo_refinement(agent, task, iterations=3):
    t0 = time.time()
    logs = []
    current_response = agent.respond(task)
    logs.append({"agent": agent.name, "role": agent.role, "round": 1,
                 "message": current_response, "phase": "initial"})
    for i in range(2, iterations + 1):
        parts = [
            "Onceki yanit:",
            current_response,
            "",
            "Bu yaniti su kriterlere gore gelistir:",
            "1. Eksik bilgileri tamamla",
            "2. Tutarsizliklari gider",
            "3. Acikligi artir",
            "4. Asil goreve daha iyi yanit ver: " + task,
            "",
            "Iyilestirilmis yanit:",
        ]
        refinement_prompt = "\n".join(parts)
        current_response = agent.respond(refinement_prompt)
        logs.append({"agent": agent.name, "role": agent.role, "round": i,
                     "message": current_response, "phase": "refinement_" + str(i - 1)})
    tokens = sum(m.tokens for m in agent.get_log())
    return OrchestratorResult(
        strategy="solo_refinement", task=task, final_answer=current_response,
        agent_logs=logs, total_tokens=tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=1,
    )


def run_sequential_chain(agents, task):
    t0 = time.time()
    logs = []
    current_out = task
    for i, agent in enumerate(agents):
        if i == 0:
            prompt = task
        else:
            parts = [
                "Onceki ajan sunu uretti:",
                current_out,
                "",
                "Orijinal gorev: " + task,
                "",
                "Senin rolun (" + agent.role + ") cercevesinde bu ciktiyi gelistir:",
            ]
            prompt = "\n".join(parts)
        response = agent.respond(prompt)
        current_out = response
        logs.append({"agent": agent.name, "role": agent.role,
                     "round": i + 1, "message": response,
                     "step": "chain_step_" + str(i + 1)})
    total_tokens = sum(sum(m.tokens for m in ag.get_log()) for ag in agents)
    return OrchestratorResult(
        strategy="sequential_chain", task=task, final_answer=current_out,
        agent_logs=logs, total_tokens=total_tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=len(agents),
    )


def run_hierarchical(leader, workers, task):
    t0 = time.time()
    logs = []
    decompose_parts = [
        "Gorev: " + task,
        "",
        "Bu gorevi " + str(len(workers)) + " alt-goreve bol.",
        "Her alt-gorevi net ve bagimsiz olarak tanimla.",
        "Format: 'Alt-gorev 1: ... / Alt-gorev 2: ...' seklinde listele.",
    ]
    decomposition = leader.respond("\n".join(decompose_parts))
    logs.append({"agent": leader.name, "role": leader.role, "round": 1,
                 "message": decomposition, "phase": "decomposition"})
    subtasks = []
    for line in decomposition.split("\n"):
        if line.strip() and ("Alt-gorev" in line or (line.strip() and line.strip()[0].isdigit())):
            subtasks.append(line.strip())
    if len(subtasks) < len(workers):
        subtasks = [worker.role + " perspektifinden gorevi analiz et." for worker in workers]
    worker_results = []
    for i, (worker, subtask) in enumerate(zip(workers, subtasks)):
        wp = "\n".join([
            "Ana gorev: " + task,
            "",
            "Senin alt-gorevin (" + worker.role + "): " + subtask,
            "",
            "Bu alt-gorevi coz:",
        ])
        result = worker.respond(wp)
        worker_results.append(result)
        logs.append({"agent": worker.name, "role": worker.role,
                     "round": i + 2, "message": result,
                     "phase": "worker_" + str(i + 1)})
    synth_lines = ["Ana gorev: " + task, "", "Alt-ajan ciktilari:"]
    for i, r in enumerate(worker_results):
        synth_lines.append("[" + workers[i].name + "]: " + r)
    synth_lines += ["", "Bu ciktilari birlestirerek kapsamli bir nihai yanit olustur:"]
    final = leader.respond("\n".join(synth_lines))
    logs.append({"agent": leader.name, "role": leader.role,
                 "round": len(workers) + 2, "message": final, "phase": "synthesis"})
    all_agents = [leader] + workers
    total_tokens = sum(sum(m.tokens for m in ag.get_log()) for ag in all_agents)
    return OrchestratorResult(
        strategy="hierarchical", task=task, final_answer=final,
        agent_logs=logs, total_tokens=total_tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=len(all_agents),
    )


def run_debate(proponent, opponent, judge, task, rounds=2):
    t0 = time.time()
    logs = []
    debate_history = ""
    for r in range(1, rounds + 1):
        prop_lines = ["Gorev: " + task, ""]
        if debate_history:
            prop_lines += ["Onceki tartisma:", debate_history, ""]
        prop_lines.append("Savunucu olarak guclu bir arguman sun:")
        prop_response = proponent.respond("\n".join(prop_lines))
        debate_history += "\n[Savunucu, Tur " + str(r) + "]: " + prop_response + "\n"
        logs.append({"agent": proponent.name, "role": "proponent",
                     "round": r, "message": prop_response})
        opp_lines = [
            "Gorev: " + task, "",
            "Tartisma gecmisi:", debate_history, "",
            "Karsi tarafin argumanlarini elestir ve karsi argumanlar sun:",
        ]
        opp_response = opponent.respond("\n".join(opp_lines))
        debate_history += "\n[Karsi Taraf, Tur " + str(r) + "]: " + opp_response + "\n"
        logs.append({"agent": opponent.name, "role": "opponent",
                     "round": r, "message": opp_response})
    judge_lines = [
        "Gorev: " + task, "",
        "Tartisma ozeti:", debate_history, "",
        "Hakem olarak:",
        "1. Her iki tarafin argumanlarini degerlendir",
        "2. Hangi argumanların daha guclu oldugunu belirle",
        "3. Orijinal gorev icin en iyi yaniti sentezle",
        "",
        "Nihai karar ve yanit:",
    ]
    judge_response = judge.respond("\n".join(judge_lines))
    logs.append({"agent": judge.name, "role": "arbitrator",
                 "round": rounds + 1, "message": judge_response})
    all_agents = [proponent, opponent, judge]
    total_tokens = sum(sum(m.tokens for m in ag.get_log()) for ag in all_agents)
    return OrchestratorResult(
        strategy="debate", task=task, final_answer=judge_response,
        agent_logs=logs, total_tokens=total_tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=3,
    )


def run_majority_voting(agents, task):
    t0 = time.time()
    logs = []
    responses = []
    for i, agent in enumerate(agents):
        response = agent.respond(task)
        responses.append(response)
        logs.append({"agent": agent.name, "role": agent.role,
                     "round": 1, "message": response, "vote_id": i})

    def score_response(r):
        words = len(r.split())
        unique = len(set(r.lower().split()))
        return words * 0.6 + unique * 0.4

    scored = [(score_response(r), i, r) for i, r in enumerate(responses)]
    scored.sort(reverse=True)
    best_idx = scored[0][1]
    winner = responses[best_idx]
    logs.append({
        "agent": "VotingSystem", "role": "aggregator", "round": 2,
        "message": "Kazanan: " + agents[best_idx].name + " skor: " + str(round(scored[0][0], 1)),
        "winner": agents[best_idx].name,
    })
    total_tokens = sum(sum(m.tokens for m in ag.get_log()) for ag in agents)
    return OrchestratorResult(
        strategy="majority_voting", task=task, final_answer=winner,
        agent_logs=logs, total_tokens=total_tokens,
        elapsed_time=round(time.time() - t0, 3), agent_count=len(agents),
    )
