"""Tests for anvil-mcp server."""

import pytest
import json
import os
from unittest.mock import patch, AsyncMock
from mcp.types import TextContent

from anvil_mcp.server import list_tools, call_tool
from anvil_mcp.client import AnvilClient, AnvilAPIError


@pytest.fixture
def mock_client():
    """Create a mock AnvilClient."""
    client = AsyncMock(spec=AnvilClient)
    return client


class TestListTools:
    """Tests for list_tools function."""

    @pytest.mark.asyncio
    async def test_returns_8_tools(self):
        """list_tools should return exactly 8 tools."""
        tools = await list_tools()
        assert len(tools) == 8

    @pytest.mark.asyncio
    async def test_tool_names(self):
        """list_tools should return tools with correct names."""
        tools = await list_tools()
        tool_names = [tool.name for tool in tools]
        assert "anvil_fill_pdf" in tool_names
        assert "anvil_generate_pdf" in tool_names
        assert "anvil_download_documents" in tool_names
        assert "anvil_current_user" in tool_names
        assert "anvil_get_pdf_template" in tool_names
        assert "anvil_get_etch_packet" in tool_names
        assert "anvil_create_etch_packet" in tool_names
        assert "anvil_generate_etch_sign_url" in tool_names


class TestAnvilFillPdf:
    """Tests for anvil_fill_pdf tool."""

    @pytest.mark.asyncio
    async def test_fill_pdf_success(self, mock_client):
        """fill_pdf should return JSON result on success."""
        mock_client.fill_pdf.return_value = {"pdf": "data", "eid": "test123"}

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_fill_pdf", {
                "cast_eid": "cast123",
                "data": {"name": "John Doe"}
            })

        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        data = json.loads(result[0].text)
        assert data["pdf"] == "data"
        assert data["eid"] == "test123"
        mock_client.fill_pdf.assert_called_once()

    @pytest.mark.asyncio
    async def test_fill_pdf_with_optional_params(self, mock_client):
        """fill_pdf should pass optional params to client."""
        mock_client.fill_pdf.return_value = {"result": "ok"}

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_fill_pdf", {
                "cast_eid": "cast123",
                "data": {"name": "John"},
                "title": "Test Title",
                "font_size": 12,
                "font_family": "Helvetica"
            })

        mock_client.fill_pdf.assert_called_once_with(
            cast_eid="cast123",
            data={"name": "John"},
            title="Test Title",
            font_size=12,
            font_family="Helvetica"
        )

    @pytest.mark.asyncio
    async def test_fill_pdf_works_without_write_flag(self, mock_client):
        """fill_pdf should work even when ANVIL_ALLOW_WRITE is not set."""
        mock_client.fill_pdf.return_value = {"result": "ok"}

        with patch.dict(os.environ, {}, clear=True):
            with patch("anvil_mcp.server.get_client", return_value=mock_client):
                result = await call_tool("anvil_fill_pdf", {
                    "cast_eid": "cast123",
                    "data": {}
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" not in data


class TestAnvilGeneratePdf:
    """Tests for anvil_generate_pdf tool."""

    @pytest.mark.asyncio
    async def test_generate_pdf_success(self, mock_client):
        """generate_pdf should return JSON result on success."""
        mock_client.generate_pdf.return_value = {"pdf": "data", "eid": "gen123"}

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_generate_pdf", {
                "type": "W2",
                "data": {"year": 2024}
            })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["pdf"] == "data"
        mock_client.generate_pdf.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_pdf_with_list_data(self, mock_client):
        """generate_pdf should handle list data."""
        mock_client.generate_pdf.return_value = {"result": "ok"}

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_generate_pdf", {
                "type": "batch",
                "data": [{"id": 1}, {"id": 2}]
            })

        mock_client.generate_pdf.assert_called_once_with(
            type="batch",
            data=[{"id": 1}, {"id": 2}],
            title=None
        )

    @pytest.mark.asyncio
    async def test_generate_pdf_works_without_write_flag(self, mock_client):
        """generate_pdf should work even when ANVIL_ALLOW_WRITE is not set."""
        mock_client.generate_pdf.return_value = {"result": "ok"}

        with patch.dict(os.environ, {}, clear=True):
            with patch("anvil_mcp.server.get_client", return_value=mock_client):
                result = await call_tool("anvil_generate_pdf", {
                    "type": "W2",
                    "data": {}
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" not in data


class TestAnvilDownloadDocuments:
    """Tests for anvil_download_documents tool."""

    @pytest.mark.asyncio
    async def test_download_documents_success(self, mock_client):
        """download_documents should return binary data info."""
        mock_client.download_documents.return_value = {
            "content_base64": "abc123",
            "content_type": "application/pdf",
            "size_bytes": 1024
        }

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_download_documents", {
                "document_group_eid": "docgroup123"
            })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["content_base64"] == "abc123"
        assert data["content_type"] == "application/pdf"
        assert data["size_bytes"] == 1024


class TestAnvilCurrentUser:
    """Tests for anvil_current_user tool."""

    @pytest.mark.asyncio
    async def test_current_user_success(self, mock_client):
        """current_user should return user data."""
        mock_client.current_user.return_value = {
            "email": "user@example.com",
            "name": "Test User"
        }

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_current_user", {})

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["email"] == "user@example.com"
        mock_client.current_user.assert_called_once()


class TestAnvilGetPdfTemplate:
    """Tests for anvil_get_pdf_template tool."""

    @pytest.mark.asyncio
    async def test_get_pdf_template_success(self, mock_client):
        """get_pdf_template should return template data."""
        mock_client.get_pdf_template.return_value = {
            "eid": "template123",
            "name": "W2 Form"
        }

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_get_pdf_template", {"eid": "template123"})

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["eid"] == "template123"
        mock_client.get_pdf_template.assert_called_once_with(eid="template123")


class TestAnvilGetEtchPacket:
    """Tests for anvil_get_etch_packet tool."""

    @pytest.mark.asyncio
    async def test_get_etch_packet_success(self, mock_client):
        """get_etch_packet should return packet data."""
        mock_client.get_etch_packet.return_value = {
            "eid": "packet123",
            "status": "pending"
        }

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_get_etch_packet", {"eid": "packet123"})

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["eid"] == "packet123"
        mock_client.get_etch_packet.assert_called_once_with(eid="packet123")


class TestAnvilCreateEtchPacket:
    """Tests for anvil_create_etch_packet tool."""

    @pytest.mark.asyncio
    async def test_create_etch_packet_write_disabled(self):
        """create_etch_packet should be blocked when ANVIL_ALLOW_WRITE is not set."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("anvil_mcp.server.get_client", return_value=AsyncMock()):
                result = await call_tool("anvil_create_etch_packet", {
                    "name": "Test Packet",
                    "files": [{"eid": "file1"}],
                    "signers": [{"email": "test@example.com"}]
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "write operations are disabled" in data["error"].lower()

    @pytest.mark.asyncio
    async def test_create_etch_packet_write_enabled(self, mock_client):
        """create_etch_packet should work when ANVIL_ALLOW_WRITE is true."""
        mock_client.create_etch_packet.return_value = {
            "eid": "newpacket123",
            "status": "created"
        }

        with patch.dict(os.environ, {"ANVIL_ALLOW_WRITE": "true"}):
            with patch("anvil_mcp.server.get_client", return_value=mock_client):
                result = await call_tool("anvil_create_etch_packet", {
                    "name": "Test Packet",
                    "files": [{"eid": "file1"}],
                    "signers": [{"email": "test@example.com"}],
                    "is_draft": False,
                    "is_test": True
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["eid"] == "newpacket123"
        mock_client.create_etch_packet.assert_called_once()


class TestAnvilGenerateEtchSignUrl:
    """Tests for anvil_generate_etch_sign_url tool."""

    @pytest.mark.asyncio
    async def test_generate_etch_sign_url_write_disabled(self):
        """generate_etch_sign_url should be blocked when ANVIL_ALLOW_WRITE is not set."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("anvil_mcp.server.get_client", return_value=AsyncMock()):
                result = await call_tool("anvil_generate_etch_sign_url", {
                    "signer_eid": "signer123",
                    "client_user_id": "user456"
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "write operations are disabled" in data["error"].lower()

    @pytest.mark.asyncio
    async def test_generate_etch_sign_url_write_enabled(self, mock_client):
        """generate_etch_sign_url should work when ANVIL_ALLOW_WRITE is true."""
        mock_client.generate_etch_sign_url.return_value = {
            "url": "https://app.useanvil.com/sign/abc123"
        }

        with patch.dict(os.environ, {"ANVIL_ALLOW_WRITE": "true"}):
            with patch("anvil_mcp.server.get_client", return_value=mock_client):
                result = await call_tool("anvil_generate_etch_sign_url", {
                    "signer_eid": "signer123",
                    "client_user_id": "user456"
                })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "url" in data
        mock_client.generate_etch_sign_url.assert_called_once_with(
            signer_eid="signer123",
            client_user_id="user456"
        )


class TestErrorHandling:
    """Tests for error handling."""

    @pytest.mark.asyncio
    async def test_anvil_api_error_returns_structured_response(self, mock_client):
        """AnvilAPIError should return structured error with status code."""
        mock_client.fill_pdf.side_effect = AnvilAPIError(
            status_code=400,
            body="Invalid cast_eid"
        )

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_fill_pdf", {
                "cast_eid": "invalid",
                "data": {}
            })

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert data["status"] == 400

    @pytest.mark.asyncio
    async def test_generic_error_returns_structured_response(self, mock_client):
        """Generic exceptions should return structured error without status."""
        mock_client.current_user.side_effect = Exception("Connection timeout")

        with patch("anvil_mcp.server.get_client", return_value=mock_client):
            result = await call_tool("anvil_current_user", {})

        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "Connection timeout" in data["error"]
        assert "status" not in data
