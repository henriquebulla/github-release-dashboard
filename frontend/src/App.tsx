import { useEffect, useState } from "react";
import { api, System } from "./api";
import { SystemsTab } from "./components/SystemsTab";
import { CompareTab } from "./components/CompareTab";
import { ScheduleTab } from "./components/ScheduleTab";

type Tab = "compare" | "schedule" | "systems";

export default function App() {
  const [systems, setSystems] = useState<System[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [tab, setTab] = useState<Tab>("compare");
  const [error, setError] = useState<string | null>(null);

  function loadSystems() {
    api
      .listSystems()
      .then((list) => {
        setSystems(list);
        setSelectedId((cur) => cur ?? (list[0]?.id ?? null));
      })
      .catch((e) => setError((e as Error).message));
  }

  useEffect(loadSystems, []);

  const selected = systems.find((s) => s.id === selectedId) ?? null;

  return (
    <div className="app">
      <header>
        <h1>GitHub Release Dashboard</h1>
        <p>De/para entre releases via GitHub: commits, Swagger e filas/tópicos.</p>
      </header>

      {error && <p className="error">{error}</p>}

      <div className="row" style={{ marginBottom: 16 }}>
        <div className="field">
          <label>Sistema</label>
          <select
            value={selectedId ?? ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
          >
            {systems.length === 0 && <option value="">— cadastre um sistema —</option>}
            {systems.map((s) => (
              <option key={s.id} value={s.id}>{s.nome}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="tabs">
        <button className={tab === "compare" ? "active" : ""} onClick={() => setTab("compare")}>
          Comparar releases
        </button>
        <button className={tab === "schedule" ? "active" : ""} onClick={() => setTab("schedule")}>
          Agendar release
        </button>
        <button className={tab === "systems" ? "active" : ""} onClick={() => setTab("systems")}>
          Sistemas
        </button>
      </div>

      {tab === "systems" && <SystemsTab systems={systems} onChanged={loadSystems} />}
      {tab === "compare" &&
        (selected ? <CompareTab system={selected} /> : <Empty />)}
      {tab === "schedule" &&
        (selected ? <ScheduleTab system={selected} /> : <Empty />)}
    </div>
  );
}

function Empty() {
  return (
    <div className="panel">
      <p className="muted">Cadastre e selecione um sistema na aba "Sistemas".</p>
    </div>
  );
}
