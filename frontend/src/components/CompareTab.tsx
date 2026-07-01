import { useEffect, useState } from "react";
import {
  api,
  CompareResult,
  ContractDiff,
  SchemaChange,
  SwaggerDiff,
  System,
} from "../api";

export function CompareTab({ system }: { system: System }) {
  const [tags, setTags] = useState<string[]>([]);
  const [base, setBase] = useState("");
  const [head, setHead] = useState("");
  const [result, setResult] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setTags([]);
    setBase("");
    setHead("");
    setResult(null);
    setError(null);
    api
      .listTags(system.id)
      .then(setTags)
      .catch((e) => setError((e as Error).message));
  }, [system.id]);

  function stripTag(t: string) {
    return t.replace(/^v/, "");
  }

  async function run() {
    if (!base || !head) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.compare(system.id, base, head));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <h2>De/para entre releases — {system.nome}</h2>
        <div className="row">
          <div className="field">
            <label>Release base</label>
            <select value={base} onChange={(e) => setBase(e.target.value)}>
              <option value="">selecione...</option>
              {tags.map((t) => (
                <option key={t} value={stripTag(t)}>{t}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Release head</label>
            <select value={head} onChange={(e) => setHead(e.target.value)}>
              <option value="">selecione...</option>
              {tags.map((t) => (
                <option key={t} value={stripTag(t)}>{t}</option>
              ))}
            </select>
          </div>
          <button className="primary" onClick={run} disabled={loading || !base || !head}>
            {loading ? "Comparando..." : "Comparar"}
          </button>
        </div>
        {tags.length === 0 && !error && <p className="muted">Carregando tags...</p>}
        {error && <p className="error">{error}</p>}
      </div>

      {result && <CompareView result={result} />}
    </div>
  );
}

function CompareView({ result }: { result: CompareResult }) {
  return (
    <>
      <div className="panel">
        <h2>
          {result.base_ref} → {result.head_ref}
          <span className="badge-count">{result.total_commits} commits</span>
        </h2>
      </div>

      <SwaggerSection title="Swagger — APIs de Serviço" sw={result.swagger_service} />
      <SwaggerSection title="Swagger — APIs de UI" sw={result.swagger_ui} />
      <ContractsSection contracts={result.contracts} />

      <div className="panel">
        <h2>Filas / Tópicos (detectados)</h2>
        <div className="grid2">
          <div>
            <h3>Novos <span className="badge-count">{result.queues.added.length}</span></h3>
            <ul className="clean">
              {result.queues.added.map((c, i) => (
                <li key={i}>
                  <span className="tag added">{c.kind}</span> <span className="mono">{c.name}</span>
                  {c.source_file && <span className="muted"> · {c.source_file}</span>}
                </li>
              ))}
              {result.queues.added.length === 0 && <li className="muted">nenhum</li>}
            </ul>
          </div>
          <div>
            <h3>Removidos <span className="badge-count">{result.queues.removed.length}</span></h3>
            <ul className="clean">
              {result.queues.removed.map((c, i) => (
                <li key={i}>
                  <span className="tag removed">{c.kind}</span> <span className="mono">{c.name}</span>
                  {c.source_file && <span className="muted"> · {c.source_file}</span>}
                </li>
              ))}
              {result.queues.removed.length === 0 && <li className="muted">nenhum</li>}
            </ul>
          </div>
        </div>
      </div>

      <div className="panel">
        <h2>Commits <span className="badge-count">{result.commits.length}</span></h2>
        <ul className="clean">
          {result.commits.map((c) => (
            <li key={c.sha}>
              <span className="mono muted">{c.sha}</span>{" "}
              {c.url ? <a href={c.url} target="_blank" rel="noreferrer">{c.message}</a> : c.message}
              {c.author && <span className="muted"> — {c.author}</span>}
            </li>
          ))}
          {result.commits.length === 0 && <li className="muted">nenhum commit entre as releases</li>}
        </ul>
      </div>
    </>
  );
}

function SwaggerSection({ title, sw }: { title: string; sw: SwaggerDiff }) {
  return (
    <div className="panel">
      <h2>{title}</h2>
      {!sw.available && <p className="muted">{sw.error ?? "Indisponível."}</p>}
      {sw.available && (
        <>
          {sw.error && <p className="muted">{sw.error}</p>}
          <div className="grid2">
            <div>
              <h3>Endpoints novos <span className="badge-count">{sw.added_paths.length}</span></h3>
              <ul className="clean">
                {sw.added_paths.map((e, i) => (
                  <li key={i}><span className="tag added">{e.method}</span> <span className="mono">{e.path}</span></li>
                ))}
                {sw.added_paths.length === 0 && <li className="muted">nenhum</li>}
              </ul>
            </div>
            <div>
              <h3>Endpoints removidos <span className="badge-count">{sw.removed_paths.length}</span></h3>
              <ul className="clean">
                {sw.removed_paths.map((e, i) => (
                  <li key={i}><span className="tag removed">{e.method}</span> <span className="mono">{e.path}</span></li>
                ))}
                {sw.removed_paths.length === 0 && <li className="muted">nenhum</li>}
              </ul>
            </div>
          </div>

          {sw.modified_paths.length > 0 && (
            <>
              <h3>Endpoints alterados <span className="badge-count">{sw.modified_paths.length}</span></h3>
              <ul className="clean">
                {sw.modified_paths.map((e, i) => (
                  <li key={i}>
                    <span className="tag modified">{e.method}</span> <span className="mono">{e.path}</span>
                    {e.details.length > 0 && (
                      <ul className="clean mono muted" style={{ marginLeft: 16 }}>
                        {e.details.map((d, j) => <li key={j}>{d}</li>)}
                      </ul>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}

          {(sw.added_schemas.length > 0 || sw.removed_schemas.length > 0) && (
            <>
              <h3>Schemas / DTOs</h3>
              <ul className="clean">
                {sw.added_schemas.map((s) => <li key={"a" + s}><span className="tag added">novo</span> <span className="mono">{s}</span></li>)}
                {sw.removed_schemas.map((s) => <li key={"r" + s}><span className="tag removed">removido</span> <span className="mono">{s}</span></li>)}
              </ul>
            </>
          )}

          {sw.modified_schemas.length > 0 && (
            <>
              <h3>Schemas alterados (campo a campo) <span className="badge-count">{sw.modified_schemas.length}</span></h3>
              {sw.modified_schemas.map((sc) => <SchemaChangeCard key={sc.name} sc={sc} />)}
            </>
          )}
        </>
      )}
    </div>
  );
}

const FIELD_LABEL: Record<string, string> = {
  added: "novo campo",
  removed: "removido",
  type_changed: "tipo alterado",
  required_changed: "obrigatoriedade",
  constraint_changed: "restrição",
};

const FIELD_TAG: Record<string, string> = {
  added: "added",
  removed: "removed",
  type_changed: "modified",
  required_changed: "modified",
  constraint_changed: "modified",
};

function SchemaChangeCard({ sc }: { sc: SchemaChange }) {
  return (
    <div className="schema-card">
      <div className="mono" style={{ fontWeight: 600, marginBottom: 6 }}>{sc.name}</div>
      <table className="field-table">
        <tbody>
          {sc.fields.map((f, i) => (
            <tr key={i}>
              <td className="mono">{f.field}</td>
              <td>
                <span className={`tag ${FIELD_TAG[f.change] ?? "modified"}`}>
                  {FIELD_LABEL[f.change] ?? f.change}
                </span>
              </td>
              <td className="mono">
                {f.before != null && <span className="before">{f.before}</span>}
                {f.before != null && f.after != null && <span className="arrow"> → </span>}
                {f.after != null && <span className="after">{f.after}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ContractsSection({ contracts }: { contracts: ContractDiff }) {
  const total =
    contracts.added.length + contracts.removed.length + contracts.modified.length;
  return (
    <div className="panel">
      <h2>Contratos de Tópicos / Filas <span className="badge-count">{total}</span></h2>
      {!contracts.available && <p className="muted">{contracts.error ?? "Indisponível."}</p>}
      {contracts.available && (
        <>
          <ul className="clean">
            {contracts.added.map((c, i) => (
              <li key={"a" + i}><span className="tag added">novo</span> <span className="mono">{c.path}</span></li>
            ))}
            {contracts.removed.map((c, i) => (
              <li key={"r" + i}><span className="tag removed">removido</span> <span className="mono">{c.path}</span></li>
            ))}
          </ul>
          {contracts.modified.map((c, i) => (
            <div key={"m" + i} style={{ marginTop: 10 }}>
              <div className="mono"><span className="tag modified">alterado</span> {c.path}</div>
              {c.diff && <pre className="diff-block">{renderDiff(c.diff)}</pre>}
            </div>
          ))}
          {total === 0 && <p className="muted">nenhuma mudança nos contratos</p>}
        </>
      )}
    </div>
  );
}

function renderDiff(diff: string) {
  return diff.split("\n").map((line, i) => {
    let cls = "";
    if (line.startsWith("+")) cls = "diff-add";
    else if (line.startsWith("-")) cls = "diff-del";
    else if (line.startsWith("@")) cls = "diff-hunk";
    return (
      <span key={i} className={cls}>
        {line}
        {"\n"}
      </span>
    );
  });
}
