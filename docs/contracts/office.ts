// Contrato do escritório 3D. Fonte: src/palacio/events.py (o JSON Schema ao lado é gerado dele).

export type EventType =
  | "agent_started" | "agent_analyzing" | "agent_completed" | "agent_error"
  | "meeting_started" | "meeting_completed" | "decision_created"
  | "risk_approved" | "risk_rejected"
  | "simulation_order_created" | "simulation_order_closed"
  | "portfolio_updated" | "market_updated" | "system_halted";

export interface OfficeEvent {
  seq: number; // cursor crescente; pode haver saltos
  event_id: string;
  type: EventType;
  agent_id: string | null;
  agent_name: string | null;
  department: string | null;
  at: string;
  activity: string;
  status: "ok" | "running" | "error" | "blocked";
  result: string | null;
  data_origin: "binance_rest" | "binance_ws" | "public_source" | "ai" | "internal" | "test";
  environment: "simulation";
  cycle_id: string | null;
  payload: Record<string, unknown>;
}

export interface AgentState {
  agent_id: string; // "22_magnus"
  number: number;
  name: string;
  role: string;
  department: string;
  department_name: string;
  status: "idle" | "working" | "error" | "no_data" | "disconnected";
  activity: string;
  last_analysis: string | null;
  last_analysis_at: string | null;
  last_activity_at: string | null;
  report: Record<string, unknown> | null;
  in_meeting: boolean;
  current_meeting_id: string | null;
  meetings_total: number;
  intelligence_type: "mathematical" | "statistical" | "llm_interpretation" | "deterministic_rules";
  uses_ai: boolean;
  ai_connected: boolean;
  model: string | null;
  last_mode: string | null; // "ia" | "calculo" | "regras"
  ai_usage_today: { calls: number; tokens: number; cost_usd: number };
  errors_total: number;
  last_error: string | null;
  last_error_at: string | null;
}

export type SocketMessage =
  | { type: "connected"; at: string; seq: number; environment: "simulation"; agents: AgentState[] }
  | { type: "heartbeat"; at: string; seq: number; status: string }
  | { type: "error"; code: string; message: string }
  | OfficeEvent;
