"""Pydantic input schemas for Anvil MCP server tools."""

from typing import Any

from pydantic import BaseModel, Field


class FillPdfInput(BaseModel):
    """Input schema for anvil_fill_pdf tool."""

    cast_eid: str = Field(description="The unique identifier (EID) of the PDF template to fill")
    data: dict[str, Any] = Field(description="Key-value pairs mapping field names to values")
    title: str | None = Field(default=None, description="Optional title for the generated PDF")
    font_size: int | None = Field(default=None, description="Optional font size for text")
    font_family: str | None = Field(default=None, description="Optional font family for text")


class GeneratePdfInput(BaseModel):
    """Input schema for anvil_generate_pdf tool."""

    type: str = Field(description="The type of PDF to generate")
    data: dict[str, Any] | list[Any] = Field(description="Data for PDF generation, either a dict or list")
    title: str | None = Field(default=None, description="Optional title for the generated PDF")


class DownloadDocumentsInput(BaseModel):
    """Input schema for anvil_download_documents tool."""

    document_group_eid: str = Field(description="The unique identifier (EID) of the document group to download")


class CurrentUserInput(BaseModel):
    """Input schema for anvil_current_user tool."""

    pass


class GetPdfTemplateInput(BaseModel):
    """Input schema for anvil_get_pdf_template tool."""

    eid: str = Field(description="The unique identifier (EID) of the PDF template")


class GetEtchPacketInput(BaseModel):
    """Input schema for anvil_get_etch_packet tool."""

    eid: str = Field(description="The unique identifier (EID) of the e-sign packet")


class CreateEtchPacketInput(BaseModel):
    """Input schema for anvil_create_etch_packet tool."""

    name: str = Field(description="Name for the e-sign packet")
    files: list[dict[str, Any]] = Field(description="List of file objects to include in the packet")
    signers: list[dict[str, Any]] = Field(description="List of signer objects for the packet")
    data: dict[str, Any] | None = Field(default=None, description="Optional data to pre-fill fields")
    is_draft: bool = Field(default=False, description="Whether to create as a draft packet")
    is_test: bool = Field(default=True, description="Whether this is a test packet")
    signature_email_subject: str | None = Field(default=None, description="Optional email subject for signature requests")
    webhook_url: str | None = Field(default=None, description="Optional webhook URL for status updates")


class GenerateEtchSignUrlInput(BaseModel):
    """Input schema for anvil_generate_etch_sign_url tool."""

    signer_eid: str = Field(description="The unique identifier (EID) of the signer")
    client_user_id: str = Field(description="The client user ID for the signer")
