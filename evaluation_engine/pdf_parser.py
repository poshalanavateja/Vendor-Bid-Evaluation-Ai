"""
PDF Document Parser

Utility module for extracting text content from PDF documents.
Uses PyMuPDF (fitz) as primary extractor with pdfplumber as fallback.
"""

import io
from typing import Optional, TypedDict


def extract_text_from_pdf(pdf_content: bytes) -> str:
    """
    Extract text content from a PDF file.
    
    Tries PyMuPDF first, falls back to pdfplumber if that fails.
    
    Args:
        pdf_content: Raw bytes of the PDF file
        
    Returns:
        Extracted text content as a string
    """
    # Try PyMuPDF first (faster and handles more cases)
    try:
        text = _extract_with_pymupdf(pdf_content)
        if text and len(text.strip()) > 100:  # Reasonable content
            return text
    except Exception:
        pass
    
    # Fallback to pdfplumber
    try:
        text = _extract_with_pdfplumber(pdf_content)
        if text:
            return text
    except Exception:
        pass
    
    return ""


def _extract_with_pymupdf(pdf_content: bytes) -> str:
    """Extract text using PyMuPDF (fitz)."""
    import fitz  # PyMuPDF
    
    text_parts = []
    
    # Open PDF from bytes
    doc = fitz.open(stream=pdf_content, filetype="pdf")
    
    for page_num, page in enumerate(doc, 1):
        page_text = page.get_text()
        if page_text.strip():
            text_parts.append(f"--- Page {page_num} ---\n{page_text}")
    
    doc.close()
    
    return "\n\n".join(text_parts)


def _extract_with_pdfplumber(pdf_content: bytes) -> str:
    """Extract text using pdfplumber."""
    import pdfplumber
    
    text_parts = []
    
    with pdfplumber.open(io.BytesIO(pdf_content)) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(f"--- Page {page_num} ---\n{page_text}")
    
    return "\n\n".join(text_parts)


def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from a PDF file on disk.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Extracted text content
    """
    with open(file_path, 'rb') as f:
        return extract_text_from_pdf(f.read())


def get_pdf_metadata(pdf_content: bytes) -> dict:
    """
    Extract metadata from a PDF file.
    
    Args:
        pdf_content: Raw bytes of the PDF file
        
    Returns:
        Dictionary with metadata fields
    """
    import fitz
    
    try:
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        metadata = doc.metadata
        page_count = len(doc)
        doc.close()
        
        return {
            "title": metadata.get("title", ""),
            "author": metadata.get("author", ""),
            "subject": metadata.get("subject", ""),
            "creator": metadata.get("creator", ""),
            "producer": metadata.get("producer", ""),
            "creation_date": metadata.get("creationDate", ""),
            "modification_date": metadata.get("modDate", ""),
            "page_count": page_count
        }
    except Exception as e:
        return {"error": str(e)}


class PageData(TypedDict):
    """Represents a single page's text content."""
    page_number: int
    text: str


def extract_pages_from_pdf(pdf_content: bytes) -> list[PageData]:
    """
    Extract text page-by-page with page numbers for the RFP pipeline.
    
    This is used by Phase 0 (Raw Text & Page Map) of the RFP Intelligence pipeline.
    Returns structured page data that enables:
    - TOC extraction from first pages
    - Safety net keyword scanning per page
    - Page number references in extracted clauses
    
    Args:
        pdf_content: Raw bytes of the PDF file
        
    Returns:
        List of PageData dicts with page_number and text
    """
    pages: list[PageData] = []
    
    # Try PyMuPDF first
    try:
        import fitz
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        
        for page_num, page in enumerate(doc, 1):
            page_text = page.get_text()
            if page_text.strip():
                pages.append(PageData(
                    page_number=page_num,
                    text=page_text.strip()
                ))
        
        doc.close()
        
        if pages:
            return pages
    except Exception:
        pass
    
    # Fallback to pdfplumber
    try:
        import pdfplumber
        import io
        
        with pdfplumber.open(io.BytesIO(pdf_content)) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    pages.append(PageData(
                        page_number=page_num,
                        text=page_text.strip()
                    ))
    except Exception:
        pass
    
    return pages
