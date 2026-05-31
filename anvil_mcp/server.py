"""Anvil MCP Server - MCP server for Anvil PDF automation and e-signature API."""

import json
import os
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import AnvilClient, AnvilAPIError
from .schemas import (
    FillPdfInput,
    GeneratePdfInput,
    DownloadDocumentsInput,
    CurrentUserInput,
    GetPdfTemplateInput,
    GetEtchPacketInput,
    CreateEtchPacketInput,
    GenerateEtchSignUrlInput,
)

APP_NAME = "anvil-mcp"
APP_VERSION = "0.1.0"

server = Server(APP_NAME)


def get_client() -> AnvilClient:
    """Create and return a new AnvilClient instance."""
    return AnvilClient()


def _check_write_enabled() -> tuple[bool, str | None]:
    """Check if write operations are enabled via environment variable.
    
    Returns:
        tuple: (is_enabled, error_message). If enabled, error_message is None.
               If disabled, is_enabled is False and error_message contains the error.
    """
    allow_write = os.environ.get("ANVIL_ALLOW_WRITE", "false").lower()
    if allow_write != "true":
        return False, "Write operations are disabled. Set ANVIL_ALLOW_WRITE=true to enable write operations."
    return True, None


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available tools for the Anvil MCP server."""
    return [
        Tool(
            name="anvil_fill_pdf",
            description="Fill a PDF template with data and return the generated PDF. Cast_eid is the template ID. Data is a dictionary of field names to values.",
            inputSchema=FillPdfInput.model_json_schema(),
        ),
        Tool(
            name="anvil_generate_pdf",
            description="Generate a PDF from a type and data. Type specifies the PDF generation type. Data can be a dict or list of records.",
            inputSchema=GeneratePdfInput.model_json_schema(),
        ),
        Tool(
            name="anvil_download_documents",
            description="Download completed documents as a ZIP archive. Document_group_eid is the ID of the document group to download.",
            inputSchema=DownloadDocumentsInput.model_json_schema(),
        ),
        Tool(
            name="anvil_current_user",
            description="Get information about the currently authenticated user.",
            inputSchema=CurrentUserInput.model_json_schema(),
        ),
        Tool(
            name="anvil_get_pdf_template",
            description="Get details about a PDF template by its eid (entity ID).",
            inputSchema=GetPdfTemplateInput.model_json_schema(),
        ),
        Tool(
            name="anvil_get_etch_packet",
            description="Get details about an e-signature (Etch) packet by its eid.",
            inputSchema=GetEtchPacketInput.model_json_schema(),
        ),
        Tool(
            name="anvil_create_etch_packet",
            description="Create a new e-signature (Etch) packet. Requires ANVIL_ALLOW_WRITE=true. Name is the packet name, files is a list of file objects, signers is a list of signer objects.",
            inputSchema=CreateEtchPacketInput.model_json_schema(),
        ),
        Tool(
            name="anvil_generate_etch_sign_url",
            description="Generate a signing URL for a signer. Requires ANVIL_ALLOW_WRITE=true. Signer_eid is the signer entity ID, client_user_id is the client user identifier.",
            inputSchema=GenerateEtchSignUrlInput.model_json_schema(),
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls by dispatching to the appropriate Anvil client method."""
    client = get_client()
    
    try:
        if name == "anvil_fill_pdf":
            input_data = FillPdfInput(**arguments)
            result = await client.fill_pdf(
                cast_eid=input_data.cast_eid,
                data=input_data.data,
                title=input_data.title,
                font_size=input_data.font_size,
                font_family=input_data.font_family,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_generate_pdf":
            input_data = GeneratePdfInput(**arguments)
            result = await client.generate_pdf(
                type=input_data.type,
                data=input_data.data,
                title=input_data.title,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_download_documents":
            input_data = DownloadDocumentsInput(**arguments)
            result = await client.download_documents(
                document_group_eid=input_data.document_group_eid,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_current_user":
            input_data = CurrentUserInput(**arguments)
            result = await client.current_user()
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_get_pdf_template":
            input_data = GetPdfTemplateInput(**arguments)
            result = await client.get_pdf_template(eid=input_data.eid)
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_get_etch_packet":
            input_data = GetEtchPacketInput(**arguments)
            result = await client.get_etch_packet(eid=input_data.eid)
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_create_etch_packet":
            is_enabled, error_message = _check_write_enabled()
            if not is_enabled:
                return [TextContent(type="text", text=json.dumps({"error": error_message}))]
            input_data = CreateEtchPacketInput(**arguments)
            result = await client.create_etch_packet(
                name=input_data.name,
                files=input_data.files,
                signers=input_data.signers,
                data=input_data.data,
                is_draft=input_data.is_draft,
                is_test=input_data.is_test,
                signature_email_subject=input_data.signature_email_subject,
                webhook_url=input_data.webhook_url,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "anvil_generate_etch_sign_url":
            is_enabled, error_message = _check_write_enabled()
            if not is_enabled:
                return [TextContent(type="text", text=json.dumps({"error": error_message}))]
            input_data = GenerateEtchSignUrlInput(**arguments)
            result = await client.generate_etch_sign_url(
                signer_eid=input_data.signer_eid,
                client_user_id=input_data.client_user_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        else:
            return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]
    
    except AnvilAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e), "status": e.status_code}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def main() -> None:
    """Run the MCP server using stdio transport."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main_sync() -> None:
    """Synchronous entry point for running the MCP server."""
    import asyncio
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()
