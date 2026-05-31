"""Anvil (useanvil.com) async client: REST PDF ops + GraphQL Etch e-sign.

Dual transport. REST host returns binary PDFs/zips (base64-encoded back to the
caller). GraphQL host handles e-sign packets and metadata reads. HTTP Basic auth:
the API key is the username, the password is empty.
"""

import base64
import os
from typing import Any

import httpx

REST_BASE_DEFAULT = "https://app.useanvil.com"
GRAPHQL_URL_DEFAULT = "https://graphql.useanvil.com"

# Exact GraphQL operations verified against the official anvilco/node-anvil SDK.
_Q_CURRENT_USER = """
query CurrentUser {
  currentUser {
    eid
    name
    email
    firstName
    lastName
    role
    organizations { eid name slug isPersonal isSubscribed }
  }
}
"""

_Q_CAST = """
query Cast($eid: String!) {
  cast(eid: $eid) {
    eid type name title isTemplate versionNumber fieldInfo config exampleData createdAt updatedAt
  }
}
"""

_Q_ETCH_PACKET = """
query EtchPacket($eid: String!) {
  etchPacket(eid: $eid) {
    eid name status isTest numberRemainingSigners webhookURL detailsURL completedAt createdAt updatedAt
    documentGroup {
      eid status files
      signers { eid aliasId routingOrder name email status signActionType }
    }
  }
}
"""

_M_CREATE_ETCH_PACKET = """
mutation CreateEtchPacket($name: String, $files: [EtchFile!], $isDraft: Boolean, $isTest: Boolean, $signatureEmailSubject: String, $signers: [JSON!], $data: JSON, $webhookURL: String) {
  createEtchPacket(name: $name, files: $files, isDraft: $isDraft, isTest: $isTest, signatureEmailSubject: $signatureEmailSubject, signers: $signers, data: $data, webhookURL: $webhookURL) {
    eid name status isTest numberRemainingSigners detailsURL webhookURL createdAt
    documentGroup {
      eid status
      signers { eid aliasId routingOrder name email status signActionType }
    }
  }
}
"""

# generateEtchSignURL returns a bare String scalar. Do NOT add a selection set.
_M_GENERATE_ETCH_SIGN_URL = """
mutation GenerateEtchSignURL($signerEid: String!, $clientUserId: String!) {
  generateEtchSignURL(signerEid: $signerEid, clientUserId: $clientUserId)
}
"""


class AnvilAPIError(Exception):
    """Raised when the Anvil API returns an error (HTTP non-2xx or GraphQL errors)."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Anvil API error: {status_code} - {body}")


class AnvilClient:
    """Async client for the Anvil REST + GraphQL APIs."""

    def __init__(self) -> None:
        self.api_key = os.environ.get("ANVIL_API_KEY", "")
        self.rest_base = os.environ.get("ANVIL_API_BASE", REST_BASE_DEFAULT).rstrip("/")
        self.graphql_url = os.environ.get("ANVIL_GRAPHQL_URL", GRAPHQL_URL_DEFAULT)
        # HTTP Basic: key as username, empty password.
        self._auth = httpx.BasicAuth(self.api_key, "")
        self._client = httpx.AsyncClient(timeout=120.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def _graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        response = await self._client.post(
            self.graphql_url,
            auth=self._auth,
            json={"query": query, "variables": variables},
        )
        if not response.is_success:
            raise AnvilAPIError(response.status_code, response.text)
        payload = response.json()
        if payload.get("errors"):
            raise AnvilAPIError(response.status_code, str(payload["errors"]))
        return payload.get("data", {})

    async def _rest_binary(self, method: str, path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        """REST call that returns a binary body (PDF or zip), base64-encoded for the caller."""
        response = await self._client.request(
            method,
            f"{self.rest_base}{path}",
            auth=self._auth,
            json=json_body,
        )
        if not response.is_success:
            raise AnvilAPIError(response.status_code, response.text)
        content = response.content
        return {
            "content_base64": base64.b64encode(content).decode("ascii"),
            "content_type": response.headers.get("content-type", "application/octet-stream"),
            "size_bytes": len(content),
        }

    # REST PDF operations (binary -> base64)
    async def fill_pdf(
        self,
        cast_eid: str,
        data: dict[str, Any],
        title: str | None = None,
        font_size: int | None = None,
        font_family: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"data": data}
        if title is not None:
            body["title"] = title
        if font_size is not None:
            body["fontSize"] = font_size
        if font_family is not None:
            body["fontFamily"] = font_family
        return await self._rest_binary("POST", f"/api/v1/fill/{cast_eid}.pdf", json_body=body)

    async def generate_pdf(
        self,
        type: str,
        data: Any,
        title: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"type": type, "data": data}
        if title is not None:
            body["title"] = title
        return await self._rest_binary("POST", "/api/v1/generate-pdf", json_body=body)

    async def download_documents(self, document_group_eid: str) -> dict[str, Any]:
        return await self._rest_binary("GET", f"/api/document-group/{document_group_eid}.zip")

    # GraphQL reads
    async def current_user(self) -> dict[str, Any]:
        return await self._graphql(_Q_CURRENT_USER, {})

    async def get_pdf_template(self, eid: str) -> dict[str, Any]:
        return await self._graphql(_Q_CAST, {"eid": eid})

    async def get_etch_packet(self, eid: str) -> dict[str, Any]:
        return await self._graphql(_Q_ETCH_PACKET, {"eid": eid})

    # GraphQL writes (e-sign)
    async def create_etch_packet(
        self,
        name: str,
        files: list[dict[str, Any]],
        signers: list[dict[str, Any]],
        data: dict[str, Any] | None = None,
        is_draft: bool = False,
        is_test: bool = True,
        signature_email_subject: str | None = None,
        webhook_url: str | None = None,
    ) -> dict[str, Any]:
        variables: dict[str, Any] = {
            "name": name,
            "files": files,
            "signers": signers,
            "isDraft": is_draft,
            "isTest": is_test,
        }
        if data is not None:
            variables["data"] = data
        if signature_email_subject is not None:
            variables["signatureEmailSubject"] = signature_email_subject
        if webhook_url is not None:
            variables["webhookURL"] = webhook_url
        return await self._graphql(_M_CREATE_ETCH_PACKET, variables)

    async def generate_etch_sign_url(self, signer_eid: str, client_user_id: str) -> dict[str, Any]:
        return await self._graphql(
            _M_GENERATE_ETCH_SIGN_URL,
            {"signerEid": signer_eid, "clientUserId": client_user_id},
        )
