/** Reauditoria: store do frontend × API local por HTTP real. Copiar para fe-integ/src/test/zz_integrado.test.ts.
 *  Env: REAUD_PY, REAUD_SERVIDOR, REAUD_RAIZ (backend), REAUD_TESTS, REAUD_DADOS, REAUD_PORTA. Só imprime o observado. */
import { spawn, spawnSync, type ChildProcess } from "node:child_process";
import { afterAll, describe, expect, it, vi } from "vitest";

const sessao = vi.hoisted(() => ({ token: "" }));
vi.mock("@/services/supabase", async (orig) => ({
  ...(await orig<object>()),
  accessToken: async () => sessao.token || null, refreshToken: async () => null, dropLocalSession: async () => {},
}));
import { engineView } from "@/lib/engine";
import { useApp } from "@/lib/store";

const E = process.env as Record<string, string>;
const PORTA = Number(E["REAUD_PORTA"] ?? 8765);
const URL_ = `http://127.0.0.1:${PORTA}`;
let proc: ChildProcess | null = null;
const espera = (ms: number) => new Promise((r) => setTimeout(r, ms));
const T = async (cmd: string, q = "") => (await fetch(`${URL_}/_t/${cmd}?${q}`)).json();
async function subir(dados: string) {
  proc = spawn(E["REAUD_PY"]!, [E["REAUD_SERVIDOR"]!, `${E["REAUD_DADOS"]}/${dados}`, String(PORTA)],
    { env: { ...process.env, PYTHONPATH: `${E["REAUD_RAIZ"]}/src;${E["REAUD_TESTS"]}` }, stdio: ["ignore", "inherit", "inherit"] });
  for (let i = 0; i < 150; i++) { try { await T("state"); return; } catch { await espera(200); } }
  throw new Error("servidor não subiu");
}
async function matar() {
  const p = proc; proc = null;
  if (!p || p.exitCode !== null) return;
  const fim = new Promise((r) => p.once("exit", r));
  spawnSync("taskkill", ["/T", "/F", "/PID", String(p.pid)]); await fim;
}
const entrar = async (role = "operador", sub = "u1", aal = "aal2") => { sessao.token = (await (await fetch(`${URL_}/_t/token?role=${role}&sub=${sub}&aal=${aal}`)).json()).token; };
const B = () => useApp.getState().backend;
const tela = () => engineView(B(), false, Date.now()).state;
const conectar = async () => { await useApp.getState().connectBackend(URL_); };
/** Força a releitura como o intervalo de 20 s faria: reconecta. */
const ver = (rotulo: string, x: unknown = "") => console.log(`>> ${rotulo}: tela=${tela()} conexao=${B().state} halted=${B().halted} carteira.halted=${(B().portfolio as { halted?: boolean } | null)?.halted}`, x === "" ? "" : JSON.stringify(x));
const parar = (liq = false) => useApp.getState().backendStop(liq);

describe("integrado", () => {
  afterAll(async () => { await useApp.getState().connectBackend(""); await matar(); });

  it("G1 carteira parada, permissões, parada com carteira ilegível, concorrência", async () => {
    await subir("a"); await entrar();
    await T("comprar"); await T("carteira_parar");
    await conectar(); ver("G1 carteira da conta parada");
    await entrar("visualizador", "v1");
    ver("visualizador para", await parar()); ver("estado após recusa");
    await entrar("operador", "u1", "aal1");
    ver("liquidar sem 2FA", await parar(true));
    await entrar(); await T("ilegivel");
    const dois = await Promise.all([parar(true), parar(true)]);
    ver("duas paradas simultâneas com carteira ilegível", dois.map((r) => (r.ok ? r.data : r)));
    await espera(1500); ver("após eventos", await T("state"));
    ver("protect", await T("protect"));
    console.log(">> alertas:", useApp.getState().envs.simulacao.alerts.map((a) => a.title).join(" | "));
  }, 60_000);

  it("reinício no meio da parada, queda e persistência", async () => {
    await matar(); await subir("b"); await entrar();
    await T("comprar"); await conectar();
    const antes = await T("state"); ver("antes", antes);
    await T("modo", "v=parada:pendura");
    const p = parar(true);
    await espera(1500); await matar();
    ver("resposta com servidor morto no meio", await p);
    await espera(1500); ver("tela com servidor fora");
    ver("parar com backend fora", await parar()); ver("tela");
    await subir("b"); await entrar();
    ver("estado persistido após reinício (antes do protect)", await T("state"));
    await conectar(); ver("reconectado");
    ver("protect", await T("protect"));
  }, 60_000);

  it("persistência de stop/alvo após reinício", async () => {
    await matar(); await subir("c"); await T("comprar");
    const a = await T("state");
    await matar(); await subir("c");
    const d = await T("state");
    console.log(">> protecao antes", JSON.stringify(a.protecao), "depois", JSON.stringify(d.protecao));
    await T("preco", "v=50"); console.log(">> stop após reinício:", JSON.stringify(await T("protect")));
    expect(d.protecao).toEqual(a.protecao);
  }, 60_000);

  it("resposta parcial de /api/risk (200 sem corpo válido)", async () => {
    await matar(); await subir("d"); await entrar(); await conectar(); ver("normal");
    await parar(); ver("parado");
    await T("modo", `v=${encodeURIComponent("risk:<html>manutencao</html>")}`);
    await espera(21_000); ver("parado; releitura periódica recebe HTML 200 (servidor segue parado)", (await T("state")).halt);
  }, 60_000);
});
