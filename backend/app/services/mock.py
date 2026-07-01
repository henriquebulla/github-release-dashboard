"""Dados mock para visualizar a aplicacao sem chamar o GitHub.

Ativado quando settings.use_mock = True. Cobre:
- seed de sistemas de exemplo (com swagger de servico, de UI e contratos)
- list_tags por sistema
- compare_releases com commits, diff detalhado de swagger (campo-a-campo),
  filas/topicos e diff de arquivos de contrato
"""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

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
from app.services.compare import render_tag

# versoes disponiveis por sistema (tags fake)
MOCK_VERSIONS = ["5.0.0", "5.1.0", "6.0.0", "6.2.0", "7.0.0", "7.1.0"]

SEED_SYSTEMS = [
    {
        "nome": "Pagamentos",
        "owner": "minha-org",
        "repo": "servico-pagamentos",
        "tag_pattern": "v{ver}",
        "swagger_service_path": "src/main/resources/openapi-service.yaml",
        "swagger_ui_path": "src/main/resources/openapi-ui.yaml",
        "contract_paths": ["contracts/topics/*.avsc"],
        "queue_config": None,
    },
    {
        "nome": "Cadastro",
        "owner": "minha-org",
        "repo": "servico-cadastro",
        "tag_pattern": "v{ver}",
        "swagger_service_path": "openapi/service.yaml",
        "swagger_ui_path": None,
        "contract_paths": None,
        "queue_config": None,
    },
    {
        "nome": "Faturamento",
        "owner": "minha-org",
        "repo": "servico-faturamento",
        "tag_pattern": "{ver}",
        "swagger_service_path": None,
        "swagger_ui_path": None,
        "contract_paths": None,
        "queue_config": None,
    },
]


def seed_systems(db: Session) -> None:
    if db.scalar(select(System).limit(1)):
        return
    for data in SEED_SYSTEMS:
        db.add(System(**data))
    db.commit()


def mock_tags(system: System) -> list[str]:
    return [render_tag(system.tag_pattern, v) for v in reversed(MOCK_VERSIONS)]


# novidades por versao para a API de SERVICO
_SERVICE_BY_VERSION: dict[str, dict] = {
    "5.1.0": {
        "commits": ["feat: paginacao na listagem", "fix: timeout no cliente http"],
        "added_endpoints": [("GET", "/v1/saldos")],
        "added_schemas": ["SaldoResponse"],
        "added_queues": [("pagamentos.saldo.consulta", "topic")],
    },
    "6.0.0": {
        "commits": [
            "feat!: novo fluxo de autorizacao",
            "refactor: extrai modulo de antifraude",
        ],
        "added_endpoints": [("POST", "/v2/autorizacoes"), ("GET", "/v2/autorizacoes/{id}")],
        "removed_endpoints": [("POST", "/v1/autorizacoes")],
        "added_schemas": ["AutorizacaoV2Request", "AutorizacaoV2Response"],
        "removed_schemas": ["AutorizacaoV1Request"],
        # AQUI esta o exemplo pedido: cnpj mudou de integer -> string
        "modified_schemas": [
            SchemaChange(
                name="ClienteRequest",
                change="modified",
                fields=[
                    SchemaFieldChange(field="cnpj", change="type_changed", before="integer (int64)", after="string"),
                    SchemaFieldChange(field="razaoSocial", change="added", after="string"),
                    SchemaFieldChange(field="tipoPessoa", change="required_changed", before="opcional", after="obrigatorio"),
                    SchemaFieldChange(field="email", change="constraint_changed", before="maxLength=60", after="maxLength=120"),
                    SchemaFieldChange(field="inscricaoEstadual", change="removed", before="string"),
                ],
            )
        ],
        "added_queues": [("pagamentos.autorizacao.v2", "topic"), ("antifraude.analise", "queue")],
        "removed_queues": [("pagamentos.autorizacao.v1", "topic")],
        "contract_mod": [
            (
                "contracts/topics/autorizacao.avsc",
                "modified",
                "--- contracts/topics/autorizacao.avsc (base)\n"
                "+++ contracts/topics/autorizacao.avsc (head)\n"
                "@@\n"
                '   { "name": "id", "type": "string" },\n'
                '-  { "name": "cnpj", "type": "long" },\n'
                '+  { "name": "cnpj", "type": "string" },\n'
                '+  { "name": "razaoSocial", "type": ["null", "string"], "default": null },\n'
                '   { "name": "valor", "type": "double" }',
            ),
        ],
    },
    "6.2.0": {
        "commits": ["feat: webhook de status", "fix: idempotencia em retries"],
        "added_endpoints": [("POST", "/v2/webhooks")],
        "added_schemas": ["WebhookConfig"],
        "added_queues": [("pagamentos.webhook.disparo", "topic")],
        "contract_add": ["contracts/topics/webhook.avsc"],
    },
    "7.0.0": {
        "commits": ["feat!: suporte a PIX", "feat: estorno parcial", "docs: atualiza openapi"],
        "added_endpoints": [("POST", "/v2/pix"), ("POST", "/v2/estornos")],
        "added_schemas": ["PixRequest", "PixResponse", "EstornoParcial"],
        "modified_schemas": [
            SchemaChange(
                name="SaldoResponse",
                change="modified",
                fields=[
                    SchemaFieldChange(field="valor", change="type_changed", before="number (float)", after="string (decimal)"),
                    SchemaFieldChange(field="moeda", change="added", after="string enum[BRL,USD]"),
                ],
            )
        ],
        "added_queues": [("pagamentos.pix.entrada", "topic"), ("pagamentos.estorno", "queue")],
        "contract_add": ["contracts/topics/pix.avsc"],
    },
    "7.1.0": {
        "commits": ["feat: limite dinamico por cliente", "fix: arredondamento de juros"],
        "added_endpoints": [("GET", "/v2/limites/{clienteId}")],
        "added_schemas": ["LimiteDinamico"],
        "added_queues": [("pagamentos.limite.atualizado", "topic")],
    },
}

# novidades por versao para a API de UI (menos coisas, so pra diferenciar)
_UI_BY_VERSION: dict[str, dict] = {
    "6.0.0": {
        "added_endpoints": [("GET", "/ui/dashboard/resumo")],
        "added_schemas": ["ResumoDashboard"],
    },
    "7.0.0": {
        "added_endpoints": [("GET", "/ui/pix/qrcode")],
        "modified_schemas": [
            SchemaChange(
                name="ResumoDashboard",
                change="modified",
                fields=[
                    SchemaFieldChange(field="totalPix", change="added", after="integer"),
                    SchemaFieldChange(field="cnpjFormatado", change="type_changed", before="integer", after="string"),
                ],
            )
        ],
    },
}


def _versions_between(base: str, head: str) -> list[str]:
    if base not in MOCK_VERSIONS or head not in MOCK_VERSIONS:
        return []
    bi, hi = MOCK_VERSIONS.index(base), MOCK_VERSIONS.index(head)
    if bi >= hi:
        return []
    return MOCK_VERSIONS[bi + 1 : hi + 1]


def _build_swagger(versions: list[str], by_version: dict, label: str, configured: bool) -> tuple[SwaggerDiff, list, list]:
    """Retorna (SwaggerDiff, added_queues, contract_ops) agregados."""
    if not configured:
        return SwaggerDiff(available=False, error=f"{label} nao configurado para este sistema."), [], []

    added_eps, removed_eps, modified_eps = [], [], []
    added_schemas, removed_schemas, modified_schemas = [], [], []
    queues_acc, contract_ops = [], []

    for ver in versions:
        info = by_version.get(ver, {})
        for m, p in info.get("added_endpoints", []):
            added_eps.append(SwaggerEndpointChange(method=m, path=p, change="added"))
        for m, p in info.get("removed_endpoints", []):
            removed_eps.append(SwaggerEndpointChange(method=m, path=p, change="removed"))
        added_schemas += info.get("added_schemas", [])
        removed_schemas += info.get("removed_schemas", [])
        modified_schemas += info.get("modified_schemas", [])
        queues_acc += [("add", n, k) for n, k in info.get("added_queues", [])]
        queues_acc += [("rem", n, k) for n, k in info.get("removed_queues", [])]
        for path in info.get("contract_add", []):
            contract_ops.append(("added", path, None))
        for path, change, diff in info.get("contract_mod", []):
            contract_ops.append((change, path, diff))

    diff = SwaggerDiff(
        available=True,
        added_paths=added_eps,
        removed_paths=removed_eps,
        modified_paths=modified_eps,
        added_schemas=sorted(set(added_schemas)),
        removed_schemas=sorted(set(removed_schemas)),
        modified_schemas=modified_schemas,
    )
    return diff, queues_acc, contract_ops


def mock_compare(system: System, base: str, head: str) -> CompareResult:
    base_ref = render_tag(system.tag_pattern, base)
    head_ref = render_tag(system.tag_pattern, head)
    versions = _versions_between(base, head)

    # commits (a partir da API de servico)
    commits: list[CommitInfo] = []
    now = datetime.utcnow()
    for vi, ver in enumerate(versions):
        info = _SERVICE_BY_VERSION.get(ver, {})
        for msg in info.get("commits", [f"chore: mudancas da {ver}"]):
            commits.append(
                CommitInfo(
                    sha=f"{abs(hash(system.nome + ver + msg)) % 0xFFFFFFFFFF:010x}",
                    message=f"[{ver}] {msg}",
                    author="dev.exemplo",
                    date=(now - timedelta(days=(len(versions) - vi) * 7)).isoformat() + "Z",
                    url=f"https://github.com/{system.owner}/{system.repo}/commit/{ver}",
                )
            )

    swagger_service, q_acc, contract_ops = _build_swagger(
        versions, _SERVICE_BY_VERSION, "Swagger de servico", bool(system.swagger_service_path)
    )
    swagger_ui, _, _ = _build_swagger(
        versions, _UI_BY_VERSION, "Swagger de UI", bool(system.swagger_ui_path)
    )

    # filas/topicos detectados
    added_q = [QueueChange(name=n, kind=k, source_file="src/main/resources/application.yml", detected_by="config")
               for op, n, k in q_acc if op == "add"]
    removed_q = [QueueChange(name=n, kind=k, source_file="src/main/resources/application.yml", detected_by="config")
                 for op, n, k in q_acc if op == "rem"]
    queues = QueueDiff(added=added_q, removed=removed_q)

    # contratos de topicos/filas (arquivos)
    if system.contract_paths:
        contracts = ContractDiff(available=True)
        for change, path, diff in contract_ops:
            fc = ContractFileChange(path=path, change=change, diff=diff)
            if change == "added":
                contracts.added.append(fc)
            elif change == "removed":
                contracts.removed.append(fc)
            else:
                contracts.modified.append(fc)
    else:
        contracts = ContractDiff(available=False, error="Nenhum arquivo de contrato configurado para este sistema.")

    return CompareResult(
        system=system.nome,
        base=base,
        head=head,
        base_ref=base_ref,
        head_ref=head_ref,
        total_commits=len(commits),
        commits=commits,
        swagger_service=swagger_service,
        swagger_ui=swagger_ui,
        queues=queues,
        contracts=contracts,
    )
