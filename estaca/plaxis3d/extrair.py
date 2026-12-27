# -*- coding: utf-8 -*-
"""Lê o Output do PLAXIS 3D depois do cálculo e grava CSV e gráficos.

  - curva carga × recalque de cada ponto de curva (topo de estaca ou centro de bloco):
    carga = ΣMstage × F do ponto, recalque = −Uz do nó  [validado na sapata: g_i.view, g_o.Nodes,
    Steps.value, Reached.SumMstage, getcurveresults(..., ResultTypes.Soil.Uz)];
  - força normal ao longo de cada estaca no último passo da fase Carga  [rodou no PLAXIS 3D real
    com uma estaca e com cinco]: getresults da fase
    inteira (X, Y, Z, N do EmbeddedBeam) e separação por estaca pela posição (x, y), como no exemplo oficial de
    força em âncora da Bentley; também tenta o atrito (Tskin);
  - resumo por estaca: N no topo e na ponta, atrito mobilizado (N_topo − N_ponta) e comparação com a resistência
    lateral e de ponta informadas (∫T_skin + F_max).
Convenção: compressão positiva nos CSV (o PLAXIS dá N negativo em compressão).
"""
from __future__ import annotations

import csv
import json
import math
import os
import re

from .api import ErroPlaxis, caiu, conectar, opcional, tentar, valor

DEC = ","


def _n(x, casas=4):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    return f"{x:.{casas}f}".replace(".", DEC)


def _vals(r):
    r = valor(r)
    try:
        return [float(v) for v in r]
    except TypeError:
        return [float(r)]


def mstage(passo):
    for nome in ("SumMstage", "SumMStage", "Mstage"):
        try:
            return float(valor(getattr(passo.Reached, nome)))
        except Exception as e:  # noqa: BLE001
            if caiu(e):
                raise
            continue
    raise ErroPlaxis("SumMstage não encontrado no passo")


def achar_fase(log, fases, nome):
    """Fase pelo nome dado na montagem. O Output acrescenta o nome interno: "Carga" vira "Carga [Phase_2]"."""
    lidas = []
    for f in fases:
        try:
            lidas.append(str(valor(f.Identification)))
        except Exception as e:  # noqa: BLE001
            if caiu(e):
                raise
            continue
        if re.sub(r"\s*\[[^\[\]]*\]\s*$", "", lidas[-1]) == nome:
            return f
    log.append(f"[ignorado] fase {nome!r} não encontrada em {lidas}; usei a última")
    return fases[-1]


class Extrator:
    def __init__(self, g_i, senha, info, host="localhost", log=None, eco=print):
        self.g_i, self.senha, self.info, self.host = g_i, senha, info, host
        self.log = log if log is not None else []
        self.eco = eco
        self.output_ok, self.religou, self.faltas = True, False, []

    def abrir_output(self):
        g_i = self.g_i
        porta = g_i.view(achar_fase(self.log, g_i.Phases, "Carga"))
        if not int(valor(porta) or 0):                      # visto no PLAXIS real quando o Output é fechado várias vezes seguidas
            raise ErroPlaxis("o PLAXIS não abriu o Output: o comando view devolveu a porta 0. Feche o Output, se ele estiver na tela, e rode de novo.")
        s_o, g_o = conectar(porta, self.senha, self.host, "Output")
        self.g_o = g_o
        self.fase = achar_fase(self.log, g_o.Phases, "Carga")
        return g_o

    # ------------------------------------------------------------------ curva
    def curva(self):
        g_o, log = self.g_o, self.log
        pontos = self.info["nomes"].get("curva") or []
        cargas = {c["alvo"]: c for c in self.info["cargas"]}
        passos = list(self.fase.Steps.value)
        linhas = []
        for k, pt in enumerate(pontos):
            no = opcional(log, f"nó de curva {k}", lambda k=k: g_o.Nodes[k],
                          lambda k=k: g_o.CurvePoints.Nodes.value[k])
            if no is None:
                continue
            F = cargas.get(pt["alvo"], {}).get("F", 0.0)
            for i, p in enumerate(passos):
                ms = opcional(log, "SumMstage", lambda p=p: mstage(p))
                uz = opcional(log, "Uz", lambda p=p, no=no: float(valor(g_o.getcurveresults(no, p, g_o.ResultTypes.Soil.Uz))))
                if ms is None or uz is None:
                    continue
                linhas.append({"ponto": pt["alvo"], "passo": i + 1, "SumMstage": ms, "carga_kN": ms * F,
                               "recalque_mm": -uz * 1000.0})
        return linhas

    # ------------------------------------------------------------------ forças nas estacas
    def _tipo(self, *nomes):
        rt = self.g_o.ResultTypes.EmbeddedBeam
        return tentar(self.log, f"ResultTypes.EmbeddedBeam {nomes}", *[lambda n=n: getattr(rt, n) for n in nomes])

    def _ler(self, tipo, passo):
        g_o = self.g_o
        return _vals(tentar(self.log, "getresults EmbeddedBeam",
                            lambda: g_o.getresults(passo, tipo, "node"),
                            lambda: g_o.getresults(self.fase, tipo, "node")))

    def forcas(self):
        log = self.log
        opcional(log, "tipos de resultado disponíveis (EmbeddedBeam)",
                 lambda: log.append("EmbeddedBeam: " + str(self.g_o.ResultTypes.EmbeddedBeam.echo())[:2000]))
        passo = list(self.fase.Steps.value)[-1]
        X = self._ler(self._tipo("X"), passo)
        Y = self._ler(self._tipo("Y"), passo)
        Z = self._ler(self._tipo("Z"), passo)
        N = self._ler(self._tipo("N", "N_3D", "Nx"), passo)
        T = opcional(log, "atrito Tskin", lambda: self._ler(self._tipo("Tskin", "TSkin", "Ts", "T_skin"), passo))
        ests = self.info["estacas"]
        por = {e["nome"]: [] for e in ests}
        for i in range(min(len(X), len(Y), len(Z), len(N))):
            melhor, dmin = None, 1e9
            for e in ests:
                dd = math.hypot(X[i] - e["x"], Y[i] - e["y"])
                if dd < dmin:
                    melhor, dmin = e, dd
            if melhor is not None and dmin <= max(0.05, melhor["D"] / 2):
                por[melhor["nome"]].append({"z": Z[i], "N": -N[i], "Tskin": (T[i] if T and i < len(T) else None)})
        for k in por:
            por[k].sort(key=lambda r: -r["z"])
        return por

    # ------------------------------------------------------------------ tudo
    def _abrir(self):
        """Abre o Output; se a conexão cair ao abrir, tenta mais uma vez."""
        try:
            self.abrir_output()
        except Exception as e:  # noqa: BLE001
            if self.religou or not caiu(e):
                raise
            self.religou = True
            self.abrir_output()

    def _ler_etapa(self, nome, ler):
        """Uma etapa da leitura. Se o Output cair, abre de novo uma vez só; se cair outra vez, desiste das que faltam."""
        while self.output_ok:
            try:
                return ler()
            except Exception as e:  # noqa: BLE001
                if not caiu(e):
                    raise
                if self.religou:
                    self.output_ok = False
                    break
                self.religou = True
                self.eco(f"    o Output parou de responder ao ler {nome}; abrindo de novo")
                try:
                    self.abrir_output()
                except Exception as e2:  # noqa: BLE001
                    self.log.append(f"[conexão] não consegui reabrir o Output: {type(e2).__name__}: {e2}"[:600])
                    self.output_ok = False
        return None

    def _faltas(self, curva, por):
        """O que devia ter vindo do Output e não veio: qualquer item torna o resultado incompleto."""
        out, fases = [], self.info.get("fases_calc")
        alvos = [p["alvo"] for p in self.info["nomes"].get("curva") or []]
        ult = {n: max([r["SumMstage"] for r in curva if r["ponto"] == n], default=0.0) for n in alvos}
        if not any(ult.values()):
            out.append("a curva carga × recalque")
        else:
            # fase concluída vai até 100 %; se o cálculo parou, ou não se sabe, vale o ponto que chegou mais longe
            topo = 1.0 if fases and all(f["ok"] for f in fases) else max(ult.values())
            curtas = [f"{n} (até {100 * v:.0f} % da carga)" for n, v in ult.items() if v < topo - 1e-3]
            if curtas:
                out.append("a curva inteira de " + ", ".join(curtas[:6]))
        sem = [e["nome"] for e in self.info["estacas"] if not por.get(e["nome"])]
        if sem:
            out.append("a força normal " + ("nas estacas" if len(sem) == len(self.info["estacas"]) else "em " + ", ".join(sem[:6])))
        return out

    def aviso_incompleto(self):
        """Texto do que faltou na leitura, ou None se veio tudo."""
        if not self.faltas:
            return None
        return ("o PLAXIS calculou, mas a leitura não trouxe " + "; ".join(self.faltas)
                + ("" if self.output_ok else ". O Output parou de responder")
                + ". O projeto calculado está salvo; os números que aparecem são parciais")

    def extrair(self, pasta):
        self.output_ok, self.religou = True, False
        self._abrir()
        curva = self._ler_etapa("a curva", lambda: opcional(self.log, "curva", self.curva)) or []
        por = self._ler_etapa("a força normal", lambda: opcional(self.log, "forças nas estacas", self.forcas)) or {}
        self.faltas = self._faltas(curva, por)
        self.dados = {"incompleto": bool(self.faltas), "faltas": self.faltas, "curva": curva, "N": por, "resumo": resumo_estacas(self.info, por)}
        os.makedirs(pasta, exist_ok=True)
        arqs = gravar(pasta, self.info, curva, por)
        with open(os.path.join(pasta, "extracao_log.json"), "w", encoding="utf-8") as fh:
            json.dump(self.log, fh, ensure_ascii=False, indent=1)
        return arqs


def resumo_estacas(info, por):
    out = []
    for e in info["estacas"]:
        rs = por.get(e["nome"]) or []
        if rs:
            nt, npn = rs[0]["N"], rs[-1]["N"]
            at = nt - npn
            out.append({"estaca": e["nome"], "N_topo_kN": nt, "N_ponta_kN": npn, "atrito_kN": at,
                        "ponta_pct": (100 * npn / nt) if nt else None, "R_lateral_kN": e["Rl"], "R_ponta_kN": e["Rp"],
                        "R_total_kN": e["R_total"], "mobilizado_pct": (100 * nt / e["R_total"]) if e["R_total"] else None})
        else:
            out.append({"estaca": e["nome"], "R_lateral_kN": e["Rl"], "R_ponta_kN": e["Rp"], "R_total_kN": e["R_total"]})
    return out


def gravar(pasta, info, curva, por):
    arqs = {}
    if curva:
        p = os.path.join(pasta, "estacas_curva.csv")
        with open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["ponto", "passo", "SumMstage", "carga_kN", "recalque_mm"])
            for r in curva:
                w.writerow([r["ponto"], r["passo"], _n(r["SumMstage"]), _n(r["carga_kN"], 1), _n(r["recalque_mm"], 3)])
        arqs["curva"] = p
    if any(por.values()):
        p = os.path.join(pasta, "estacas_N.csv")
        with open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["estaca", "z_m", "N_kN_compressao_positiva", "Tskin_kN_m"])
            for k, rs in por.items():
                for r in rs:
                    w.writerow([k, _n(r["z"], 3), _n(r["N"], 1), _n(r["Tskin"], 2) if r["Tskin"] is not None else ""])
        arqs["N"] = p
    res = resumo_estacas(info, por)
    p = os.path.join(pasta, "estacas_resumo.csv")
    cols = ["estaca", "N_topo_kN", "N_ponta_kN", "atrito_kN", "ponta_pct", "R_lateral_kN", "R_ponta_kN", "R_total_kN",
            "mobilizado_pct"]
    with open(p, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(cols)
        for r in res:
            w.writerow([r.get(c) if c == "estaca" else _n(r.get(c), 1) for c in cols])
    arqs["resumo"] = p
    arqs.update(graficos(pasta, curva, por))
    return arqs


def graficos(pasta, curva, por):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return {}
    azul = (21 / 255, 102 / 255, 209 / 255)
    cores = [azul, "#0e7a5a", "#b26a00", "#8a4fd0", "#5a6f8c", "#c2185b", "#00838f", "#6d4c41"]
    arqs = {}
    if curva:
        fig, ax = plt.subplots(figsize=(7, 5))
        pts = []
        for r in curva:
            if r["ponto"] not in pts:
                pts.append(r["ponto"])
        for i, pnome in enumerate(pts[:8]):
            rs = [r for r in curva if r["ponto"] == pnome]
            ax.plot([0.0] + [r["carga_kN"] for r in rs], [0.0] + [r["recalque_mm"] for r in rs], marker="o", ms=3,
                    color=cores[i], label=pnome)
        ax.invert_yaxis()
        ax.set_xlabel("Carga no topo (kN)")
        ax.set_ylabel("Recalque (mm)")
        ax.set_title("Curva carga × recalque (PLAXIS 3D)")
        ax.grid(alpha=.3)
        ax.legend(fontsize=8)
        p = os.path.join(pasta, "estacas_curva.png")
        fig.tight_layout()
        fig.savefig(p, dpi=150)
        plt.close(fig)
        arqs["grafico_curva"] = p
    ok = {k: v for k, v in por.items() if v}
    if ok:
        fig, ax = plt.subplots(figsize=(5.5, 7))
        for i, (k, rs) in enumerate(list(ok.items())[:8]):
            ax.plot([r["N"] for r in rs], [r["z"] for r in rs], color=cores[i], label=k)
        ax.set_xlabel("Força normal N (kN, compressão +)")
        ax.set_ylabel("z (m)")
        ax.set_title("Força normal ao longo das estacas")
        ax.grid(alpha=.3)
        ax.legend(fontsize=8)
        p = os.path.join(pasta, "estacas_N.png")
        fig.tight_layout()
        fig.savefig(p, dpi=150)
        plt.close(fig)
        arqs["grafico_N"] = p
    return arqs
