import { useEffect, useState } from "react";
import { api, PlannedItem, ScheduledRelease, System } from "../api";

type NewItem = Omit<PlannedItem, "id">;

const EMPTY_ITEM: NewItem = { titulo: "", descricao: "", tipo: "feature", status: "planejado" };

export function ScheduleTab({ system }: { system: System }) {
  const [schedules, setSchedules] = useState<ScheduledRelease[]>([]);
  const [version, setVersion] = useState("");
  const [date, setDate] = useState("");
  const [items, setItems] = useState<NewItem[]>([{ ...EMPTY_ITEM }]);
  const [error, setError] = useState<string | null>(null);

  function load() {
    api.listSchedules(system.id).then(setSchedules).catch((e) => setError((e as Error).message));
  }

  useEffect(load, [system.id]);

  function updateItem(idx: number, patch: Partial<NewItem>) {
    setItems(items.map((it, i) => (i === idx ? { ...it, ...patch } : it)));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.createSchedule({
        system_id: system.id,
        target_version: version,
        data_prevista: date || null,
        items: items
          .filter((it) => it.titulo.trim())
          .map((it) => ({ ...it, descricao: it.descricao || null })),
      });
      setVersion("");
      setDate("");
      setItems([{ ...EMPTY_ITEM }]);
      load();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function remove(id: number) {
    if (!confirm("Remover este agendamento?")) return;
    await api.deleteSchedule(id);
    load();
  }

  return (
    <div>
      <div className="panel">
        <h2>Agendar release futura — {system.nome}</h2>
        <form onSubmit={submit}>
          <div className="row">
            <div className="field">
              <label>Versao alvo</label>
              <input value={version} onChange={(e) => setVersion(e.target.value)} placeholder="8.0.0" required />
            </div>
            <div className="field">
              <label>Data prevista</label>
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </div>
          </div>

          <h3>Itens planejados</h3>
          {items.map((it, idx) => (
            <div className="row" key={idx} style={{ marginBottom: 8 }}>
              <div className="field" style={{ flex: 1 }}>
                <label>Titulo</label>
                <input
                  value={it.titulo}
                  onChange={(e) => updateItem(idx, { titulo: e.target.value })}
                  placeholder="CNPJ alfanumerico"
                />
              </div>
              <div className="field" style={{ flex: 2 }}>
                <label>Descricao</label>
                <input
                  value={it.descricao ?? ""}
                  onChange={(e) => updateItem(idx, { descricao: e.target.value })}
                  placeholder="detalhes..."
                />
              </div>
              <div className="field">
                <label>Tipo</label>
                <select value={it.tipo} onChange={(e) => updateItem(idx, { tipo: e.target.value })}>
                  <option value="feature">feature</option>
                  <option value="hotfix">hotfix</option>
                </select>
              </div>
              <button type="button" className="ghost" onClick={() => setItems(items.filter((_, i) => i !== idx))}>
                x
              </button>
            </div>
          ))}
          <button type="button" className="ghost" onClick={() => setItems([...items, { ...EMPTY_ITEM }])}>
            + adicionar item
          </button>

          <div style={{ marginTop: 14 }}>
            <button className="primary">Salvar agendamento</button>
          </div>
        </form>
        {error && <p className="error">{error}</p>}
      </div>

      <div className="panel">
        <h2>Roadmap <span className="badge-count">{schedules.length}</span></h2>
        {schedules.length === 0 && <p className="muted">Nenhum agendamento ainda.</p>}
        {schedules.map((s) => (
          <div key={s.id} style={{ borderBottom: "1px solid var(--border)", padding: "12px 0" }}>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <strong>
                v{s.target_version}{" "}
                <span className="tag modified">{s.status}</span>
                {s.data_prevista && <span className="muted"> · {s.data_prevista}</span>}
              </strong>
              <button className="ghost danger" onClick={() => remove(s.id)}>remover</button>
            </div>
            <ul className="clean" style={{ marginTop: 8 }}>
              {s.items.map((it) => (
                <li key={it.id}>
                  <span className="tag added">{it.tipo}</span> <strong>{it.titulo}</strong>
                  {it.descricao && <span className="muted"> — {it.descricao}</span>}
                </li>
              ))}
              {s.items.length === 0 && <li className="muted">sem itens</li>}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
