import { useState } from "react";
import { api, System, SystemInput } from "../api";

const EMPTY: SystemInput = {
  nome: "",
  owner: "",
  repo: "",
  tag_pattern: "v{ver}",
  swagger_service_path: "",
  swagger_ui_path: "",
  contract_paths: null,
  queue_config: null,
};

export function SystemsTab({
  systems,
  onChanged,
}: {
  systems: System[];
  onChanged: () => void;
}) {
  const [form, setForm] = useState<SystemInput>(EMPTY);
  const [contractsText, setContractsText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const contract_paths = contractsText
        .split(/[\n,]/)
        .map((s) => s.trim())
        .filter(Boolean);
      await api.createSystem({
        ...form,
        swagger_service_path: form.swagger_service_path || null,
        swagger_ui_path: form.swagger_ui_path || null,
        contract_paths: contract_paths.length ? contract_paths : null,
      });
      setForm(EMPTY);
      setContractsText("");
      onChanged();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function remove(id: number) {
    if (!confirm("Remover este sistema e seus agendamentos?")) return;
    await api.deleteSystem(id);
    onChanged();
  }

  return (
    <div>
      <div className="panel">
        <h2>Cadastrar sistema</h2>
        <p className="muted" style={{ marginTop: -6 }}>
          Os campos de Swagger e contratos são <strong>opcionais</strong>. Quando
          preenchidos, o de/para mostra a mudança detalhada de cada um.
        </p>
        <form onSubmit={submit}>
          <div className="row">
            <div className="field">
              <label>Nome</label>
              <input
                value={form.nome}
                onChange={(e) => setForm({ ...form, nome: e.target.value })}
                placeholder="Pagamentos"
                required
              />
            </div>
            <div className="field">
              <label>Owner (org/usuario)</label>
              <input
                value={form.owner}
                onChange={(e) => setForm({ ...form, owner: e.target.value })}
                placeholder="minha-org"
                required
              />
            </div>
            <div className="field">
              <label>Repo</label>
              <input
                value={form.repo}
                onChange={(e) => setForm({ ...form, repo: e.target.value })}
                placeholder="servico-pagamentos"
                required
              />
            </div>
            <div className="field">
              <label>Padrao da tag</label>
              <input
                value={form.tag_pattern}
                onChange={(e) => setForm({ ...form, tag_pattern: e.target.value })}
                placeholder="v{ver}"
              />
            </div>
          </div>

          <h3>Contratos (opcionais)</h3>
          <div className="row">
            <div className="field" style={{ flex: 1 }}>
              <label>Swagger das APIs de serviço</label>
              <input
                value={form.swagger_service_path ?? ""}
                onChange={(e) => setForm({ ...form, swagger_service_path: e.target.value })}
                placeholder="src/main/resources/openapi-service.yaml"
              />
            </div>
            <div className="field" style={{ flex: 1 }}>
              <label>Swagger das APIs de UI</label>
              <input
                value={form.swagger_ui_path ?? ""}
                onChange={(e) => setForm({ ...form, swagger_ui_path: e.target.value })}
                placeholder="src/main/resources/openapi-ui.yaml"
              />
            </div>
          </div>
          <div className="row">
            <div className="field" style={{ flex: 1 }}>
              <label>Arquivos de contrato de tópicos/filas (um por linha; aceita glob)</label>
              <textarea
                value={contractsText}
                onChange={(e) => setContractsText(e.target.value)}
                placeholder={"contracts/topics/*.avsc\ncontracts/queues/*.json"}
                rows={3}
              />
            </div>
          </div>

          <div style={{ marginTop: 12 }}>
            <button className="primary" disabled={saving}>
              {saving ? "Salvando..." : "Adicionar"}
            </button>
          </div>
        </form>
        {error && <p className="error">{error}</p>}
      </div>

      <div className="panel">
        <h2>Sistemas cadastrados <span className="badge-count">{systems.length}</span></h2>
        {systems.length === 0 && <p className="muted">Nenhum sistema ainda.</p>}
        <ul className="clean">
          {systems.map((s) => (
            <li key={s.id} style={{ display: "flex", justifyContent: "space-between" }}>
              <span>
                <strong>{s.nome}</strong>{" "}
                <span className="mono muted">
                  {s.owner}/{s.repo} · tag {s.tag_pattern}
                </span>
                <div className="mono muted" style={{ fontSize: 12, marginTop: 4 }}>
                  {s.swagger_service_path ? `serviço: ${s.swagger_service_path}` : "serviço: —"}
                  {" · "}
                  {s.swagger_ui_path ? `ui: ${s.swagger_ui_path}` : "ui: —"}
                  {" · "}
                  {s.contract_paths?.length ? `contratos: ${s.contract_paths.join(", ")}` : "contratos: —"}
                </div>
              </span>
              <button className="ghost danger" onClick={() => remove(s.id)}>
                remover
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
