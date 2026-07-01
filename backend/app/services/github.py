import base64

import httpx

from app.config import get_settings

settings = get_settings()


class GitHubError(Exception):
    pass


class GitHubClient:
    def __init__(self, token: str | None = None, base_url: str | None = None):
        self.base_url = (base_url or settings.github_api_url).rstrip("/")
        token = token or settings.github_token
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.AsyncClient(headers=headers, timeout=30.0)

    async def __aenter__(self) -> "GitHubClient":
        return self

    async def __aexit__(self, *exc) -> None:
        await self._client.aclose()

    async def _get(self, path: str, **params) -> httpx.Response:
        resp = await self._client.get(f"{self.base_url}{path}", params=params or None)
        if resp.status_code == 404:
            raise GitHubError(f"Nao encontrado: {path}")
        if resp.status_code == 401:
            raise GitHubError("GitHub token invalido ou ausente (401).")
        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            raise GitHubError("Rate limit do GitHub atingido.")
        resp.raise_for_status()
        return resp

    async def list_tags(self, owner: str, repo: str, per_page: int = 100) -> list[str]:
        """Retorna todas as tags do repo (paginado)."""
        tags: list[str] = []
        page = 1
        while True:
            resp = await self._get(
                f"/repos/{owner}/{repo}/tags", per_page=per_page, page=page
            )
            batch = resp.json()
            if not batch:
                break
            tags.extend(t["name"] for t in batch)
            if len(batch) < per_page:
                break
            page += 1
        return tags

    async def compare(self, owner: str, repo: str, base: str, head: str) -> dict:
        """GET /repos/{owner}/{repo}/compare/{base}...{head}"""
        resp = await self._get(f"/repos/{owner}/{repo}/compare/{base}...{head}")
        return resp.json()

    async def list_tree(self, owner: str, repo: str, ref: str) -> list[str]:
        """Lista todos os caminhos de arquivo (blobs) do repo num ref (recursivo)."""
        try:
            resp = await self._get(
                f"/repos/{owner}/{repo}/git/trees/{ref}", recursive=1
            )
        except GitHubError:
            return []
        data = resp.json()
        return [
            item["path"]
            for item in data.get("tree", [])
            if item.get("type") == "blob"
        ]

    async def get_file(self, owner: str, repo: str, path: str, ref: str) -> str | None:
        """Conteudo de um arquivo num ref especifico. None se nao existir."""
        try:
            resp = await self._get(
                f"/repos/{owner}/{repo}/contents/{path}", ref=ref
            )
        except GitHubError:
            return None
        data = resp.json()
        if isinstance(data, list):
            return None  # e um diretorio
        if data.get("encoding") == "base64":
            return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        return data.get("content")
