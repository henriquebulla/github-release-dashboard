"""Servico de comparacao entre duas releases de um sistema.

Produz:
- lista de commits entre base e head
- diff do contrato Swagger/OpenAPI das APIs de servico e de UI
  (paths, schemas e mudancas campo-a-campo nos schemas)
- diff de filas/topicos (Kafka, RabbitMQ, SQS...) detectados por regex
- diff dos arquivos de contrato de topicos/filas (AVRO, JSON schema...)
"""
import asyncio
import difflib
import fnmatch
import json
import re

import yaml

from app.models.system import System
from app.schemas.compare import (
    CommitInfo,
    CompareResult,
    ContractDiff,
    ContractFileChange,
    QueueChange,
    QueueDiff,
    SchemaChange,
    SchemaFieldChange,
    SwaggerDiff,
    SwaggerEndpointChange,
)
from app.services.github import GitHubClient


def render_tag(tag_pattern: str, version: str) -> str:
    """Aplica o padrao de tag do sistema. Ex: 'v{ver}' + '5.0.0' -> 'v5.0.0'."""
    return (tag_pattern or "{ver}").replace("{ver}", version)


def _parse_openapi(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        return yaml.safe_load(raw)  # yaml.safe_load tambem entende JSON
    except yaml.YAMLError:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None


_HTTP_METHODS = {"get", "put", "post", "delete", "patch", "options", "head", "trace"}


def _flatten_endpoints(spec: dict) -> dict[tuple[str, str], dict]:
    """Retorna {(METHOD, path): operation_obj}."""
    out: dict[tuple[str, str], dict] = {}
    for path, item in (spec.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for method, op in item.items():
            if method.lower() in _HTTP_METHODS:
                out[(method.upper(), path)] = op if isinstance(op, dict) else {}
    return out


def _op_signature(op: dict) -> set[str]:
    """Conjunto simplificado de parametros/respostas pra detectar 'modificado'."""
    sig: set[str] = set()
    for p in op.get("parameters") or []:
        if isinstance(p, dict):
            sig.add(f"param:{p.get('in')}:{p.get('name')}:req={p.get('required', False)}")
    for code in (op.get("responses") or {}):
        sig.add(f"resp:{code}")
    if "requestBody" in op:
        sig.add("requestBody")
    return sig


# ---------------------------------------------------------------------------
# Diff campo-a-campo de schemas (DTOs) -> é aqui que aparece "cnpj: integer -> string"
# ---------------------------------------------------------------------------

def _type_repr(prop: dict) -> str:
    """Representacao legivel do tipo de uma propriedade do OpenAPI."""
    if not isinstance(prop, dict):
        return str(prop)
    if "$ref" in prop:
        return prop["$ref"].split("/")[-1]
    t = prop.get("type")
    if t == "array":
        items = prop.get("items") or {}
        return f"array<{_type_repr(items)}>"
    parts: list[str] = []
    if t:
        parts.append(str(t))
    if prop.get("format"):
        parts.append(f"({prop['format']})")
    if prop.get("enum"):
        parts.append("enum[" + ",".join(map(str, prop["enum"])) + "]")
    return " ".join(parts) if parts else "object"


_CONSTRAINT_KEYS = [
    "maxLength", "minLength", "pattern", "maximum", "minimum",
    "maxItems", "minItems", "nullable", "default",
]


def _constraints_repr(prop: dict) -> str:
    if not isinstance(prop, dict):
        return ""
    items = [f"{k}={prop[k]}" for k in _CONSTRAINT_KEYS if k in prop]
    return ", ".join(items)


def diff_schema_fields(base: dict, head: dict) -> list[SchemaFieldChange]:
    """Compara as propriedades de um schema entre base e head."""
    changes: list[SchemaFieldChange] = []
    base_props = (base.get("properties") or {}) if isinstance(base, dict) else {}
    head_props = (head.get("properties") or {}) if isinstance(head, dict) else {}
    base_required = set(base.get("required") or []) if isinstance(base, dict) else set()
    head_required = set(head.get("required") or []) if isinstance(head, dict) else set()

    all_fields = sorted(set(base_props) | set(head_props))
    for f in all_fields:
        in_base = f in base_props
        in_head = f in head_props
        if in_head and not in_base:
            changes.append(
                SchemaFieldChange(field=f, change="added", after=_type_repr(head_props[f]))
            )
            continue
        if in_base and not in_head:
            changes.append(
                SchemaFieldChange(field=f, change="removed", before=_type_repr(base_props[f]))
            )
            continue
        # existe nos dois -> verifica tipo, restricoes
        b, h = base_props[f], head_props[f]
        b_type, h_type = _type_repr(b), _type_repr(h)
        if b_type != h_type:
            changes.append(
                SchemaFieldChange(field=f, change="type_changed", before=b_type, after=h_type)
            )
        else:
            b_con, h_con = _constraints_repr(b), _constraints_repr(h)
            if b_con != h_con:
                changes.append(
                    SchemaFieldChange(
                        field=f, change="constraint_changed",
                        before=b_con or "(sem restricoes)", after=h_con or "(sem restricoes)",
                    )
                )

    # mudancas em required (campo passou a ser obrigatorio ou deixou de ser)
    for f in sorted((base_required | head_required)):
        was = f in base_required
        now = f in head_required
        if was != now:
            changes.append(
                SchemaFieldChange(
                    field=f, change="required_changed",
                    before="obrigatorio" if was else "opcional",
                    after="obrigatorio" if now else "opcional",
                )
            )
    return changes


def diff_swagger(base_raw: str | None, head_raw: str | None, label: str = "Swagger") -> SwaggerDiff:
    base_spec = _parse_openapi(base_raw)
    head_spec = _parse_openapi(head_raw)

    if base_spec is None and head_spec is None:
        return SwaggerDiff(available=False, error=f"{label} nao encontrado em nenhuma das releases.")
    if head_spec is None:
        return SwaggerDiff(available=False, error=f"{label} nao encontrado na release head.")
    if base_spec is None:
        head_eps = _flatten_endpoints(head_spec)
        diff = SwaggerDiff(available=True, error=f"{label} ausente na base; tudo considerado novo.")
        diff.added_paths = [
            SwaggerEndpointChange(method=m, path=p, change="added")
            for (m, p) in sorted(head_eps)
        ]
        diff.added_schemas = sorted((head_spec.get("components", {}) or {}).get("schemas", {}) or {})
        return diff

    base_eps = _flatten_endpoints(base_spec)
    head_eps = _flatten_endpoints(head_spec)
    base_keys = set(base_eps)
    head_keys = set(head_eps)

    diff = SwaggerDiff(available=True)
    diff.added_paths = [
        SwaggerEndpointChange(method=m, path=p, change="added")
        for (m, p) in sorted(head_keys - base_keys)
    ]
    diff.removed_paths = [
        SwaggerEndpointChange(method=m, path=p, change="removed")
        for (m, p) in sorted(base_keys - head_keys)
    ]
    for key in sorted(base_keys & head_keys):
        b_sig = _op_signature(base_eps[key])
        h_sig = _op_signature(head_eps[key])
        if b_sig != h_sig:
            details = [f"+ {x}" for x in sorted(h_sig - b_sig)]
            details += [f"- {x}" for x in sorted(b_sig - h_sig)]
            m, p = key
            diff.modified_paths.append(
                SwaggerEndpointChange(method=m, path=p, change="modified", details=details)
            )

    base_schemas = (base_spec.get("components", {}) or {}).get("schemas", {}) or {}
    head_schemas = (head_spec.get("components", {}) or {}).get("schemas", {}) or {}
    diff.added_schemas = sorted(set(head_schemas) - set(base_schemas))
    diff.removed_schemas = sorted(set(base_schemas) - set(head_schemas))
    for name in sorted(set(base_schemas) & set(head_schemas)):
        field_changes = diff_schema_fields(base_schemas[name], head_schemas[name])
        if field_changes:
            diff.modified_schemas.append(
                SchemaChange(name=name, change="modified", fields=field_changes)
            )
    return diff


DEFAULT_QUEUE_CONFIG = {
    "globs": ["**/*.yml", "**/*.yaml", "**/*.properties", "**/*.java", "**/*.kt"],
    "patterns": [
        r"@KafkaListener\([^)]*topics\s*=\s*[\"']([\w.\-]+)[\"']",
        r"@RabbitListener\([^)]*queues\s*=\s*[\"']([\w.\-]+)[\"']",
        r"topics?\s*[:=]\s*[\"']?([\w.\-]+)[\"']?",
        r"queue\s*[:=]\s*[\"']?([\w.\-]+)[\"']?",
        r"destination\s*[:=]\s*[\"']?([\w.\-/]+)[\"']?",
    ],
}


def _match_globs(paths: list[str], globs: list[str]) -> list[str]:
    return [p for p in paths if any(fnmatch.fnmatch(p, g) for g in globs)]


def _extract_queues(files: dict[str, str], patterns: list[str]) -> dict[str, QueueChange]:
    compiled = [re.compile(pat) for pat in patterns]
    found: dict[str, QueueChange] = {}
    for path, content in files.items():
        if not content:
            continue
        for rx in compiled:
            for m in rx.finditer(content):
                name = (m.group(1) if m.groups() else m.group(0)).strip()
                if not name or name in found:
                    continue
                lower = path.lower()
                kind = "topic" if ("topic" in m.group(0).lower() or "kafka" in lower) else "queue"
                detected = "code" if lower.endswith((".java", ".kt")) else "config"
                found[name] = QueueChange(
                    name=name, kind=kind, source_file=path, detected_by=detected
                )
    return found


async def _collect_queues(
    gh: GitHubClient, system: System, ref: str, config: dict
) -> dict[str, QueueChange]:
    globs = config.get("globs") or DEFAULT_QUEUE_CONFIG["globs"]
    patterns = config.get("patterns") or DEFAULT_QUEUE_CONFIG["patterns"]
    tree = await gh.list_tree(system.owner, system.repo, ref)
    matched = _match_globs(tree, globs)[:80]
    files: dict[str, str] = {}
    results = await asyncio.gather(
        *(gh.get_file(system.owner, system.repo, p, ref) for p in matched)
    )
    for p, content in zip(matched, results):
        if content:
            files[p] = content
    return _extract_queues(files, patterns)


def diff_queues(
    base: dict[str, QueueChange], head: dict[str, QueueChange]
) -> QueueDiff:
    added = [head[n] for n in sorted(set(head) - set(base))]
    removed = [base[n] for n in sorted(set(base) - set(head))]
    return QueueDiff(added=added, removed=removed)


# ---------------------------------------------------------------------------
# Diff dos arquivos de contrato de topicos/filas
# ---------------------------------------------------------------------------

async def _collect_contract_files(
    gh: GitHubClient, system: System, ref: str, patterns: list[str]
) -> dict[str, str]:
    """Resolve os contract_paths (que podem ser globs) e baixa o conteudo."""
    tree = await gh.list_tree(system.owner, system.repo, ref)
    matched: set[str] = set()
    for pat in patterns:
        if any(ch in pat for ch in "*?["):
            matched.update(_match_globs(tree, [pat]))
        else:
            matched.add(pat)  # caminho explicito
    matched_list = sorted(matched)[:80]
    files: dict[str, str] = {}
    results = await asyncio.gather(
        *(gh.get_file(system.owner, system.repo, p, ref) for p in matched_list)
    )
    for p, content in zip(matched_list, results):
        if content is not None:
            files[p] = content
    return files


def diff_contracts(base: dict[str, str], head: dict[str, str]) -> ContractDiff:
    diff = ContractDiff(available=True)
    for p in sorted(set(head) - set(base)):
        diff.added.append(ContractFileChange(path=p, change="added"))
    for p in sorted(set(base) - set(head)):
        diff.removed.append(ContractFileChange(path=p, change="removed"))
    for p in sorted(set(base) & set(head)):
        if base[p] != head[p]:
            ud = "\n".join(
                difflib.unified_diff(
                    base[p].splitlines(),
                    head[p].splitlines(),
                    fromfile=f"{p} (base)",
                    tofile=f"{p} (head)",
                    lineterm="",
                )
            )
            diff.modified.append(ContractFileChange(path=p, change="modified", diff=ud))
    return diff


async def compare_releases(
    system: System, base_version: str, head_version: str
) -> CompareResult:
    base_ref = render_tag(system.tag_pattern, base_version)
    head_ref = render_tag(system.tag_pattern, head_version)

    async with GitHubClient() as gh:
        comp = await gh.compare(system.owner, system.repo, base_ref, head_ref)
        commits = [
            CommitInfo(
                sha=c["sha"][:10],
                message=c["commit"]["message"].splitlines()[0] if c["commit"]["message"] else "",
                author=(c["commit"].get("author") or {}).get("name"),
                date=(c["commit"].get("author") or {}).get("date"),
                url=c.get("html_url"),
            )
            for c in comp.get("commits", [])
        ]

        async def _swagger(path: str | None, label: str) -> SwaggerDiff:
            if not path:
                return SwaggerDiff(available=False, error=f"{label} nao configurado para este sistema.")
            base_raw, head_raw = await asyncio.gather(
                gh.get_file(system.owner, system.repo, path, base_ref),
                gh.get_file(system.owner, system.repo, path, head_ref),
            )
            return diff_swagger(base_raw, head_raw, label)

        swagger_service, swagger_ui = await asyncio.gather(
            _swagger(system.swagger_service_path, "Swagger de servico"),
            _swagger(system.swagger_ui_path, "Swagger de UI"),
        )

        # Filas / topicos (deteccao por regex)
        config = system.queue_config or DEFAULT_QUEUE_CONFIG
        base_q, head_q = await asyncio.gather(
            _collect_queues(gh, system, base_ref, config),
            _collect_queues(gh, system, head_ref, config),
        )
        queues = diff_queues(base_q, head_q)

        # Contratos de topicos/filas (arquivos)
        if system.contract_paths:
            base_c, head_c = await asyncio.gather(
                _collect_contract_files(gh, system, base_ref, system.contract_paths),
                _collect_contract_files(gh, system, head_ref, system.contract_paths),
            )
            contracts = diff_contracts(base_c, head_c)
        else:
            contracts = ContractDiff(
                available=False, error="Nenhum arquivo de contrato configurado para este sistema."
            )

    return CompareResult(
        system=system.nome,
        base=base_version,
        head=head_version,
        base_ref=base_ref,
        head_ref=head_ref,
        total_commits=len(commits),
        commits=commits,
        swagger_service=swagger_service,
        swagger_ui=swagger_ui,
        queues=queues,
        contracts=contracts,
    )
