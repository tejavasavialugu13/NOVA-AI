"""
NOVA AI 2.0
File: backend/document_processor.py

Document processing:
- PDF, DOCX, TXT, MD and CSV support
- File validation and secure storage
- Text extraction
- Document metadata
- Text length protection
"""

import csv
import io
import logging
import uuid

from pathlib import Path
from werkzeug.utils import secure_filename

from backend.config import (
    DOCUMENT_UPLOAD_DIR,
    MAX_UPLOAD_SIZE,
    MAX_DOCUMENT_TEXT_LENGTH,
    ALLOWED_DOCUMENT_EXTENSIONS,
    logger,
)


def get_file_extension(filename):
    """Return a lowercase file extension."""
    return Path(filename).suffix.lower().lstrip(".")


def is_allowed_document(filename):
    """Check whether a document extension is supported."""
    extension = get_file_extension(filename)
    return extension in ALLOWED_DOCUMENT_EXTENSIONS


def validate_document_file(file):
    """Validate an uploaded document."""
    if file is None:
        return False, "No document was provided."

    filename = secure_filename(file.filename or "")

    if not filename:
        return False, "Invalid filename."

    if not is_allowed_document(filename):
        return False, "Unsupported document format."

    try:
        file.stream.seek(0, 2)
        file_size = file.stream.tell()
        file.stream.seek(0)

        if file_size == 0:
            return False, "The uploaded document is empty."

        if file_size > MAX_UPLOAD_SIZE:
            return False, "Document exceeds the maximum upload size."

        return True, {
            "filename": filename,
            "size": file_size,
            "extension": get_file_extension(filename),
        }

    except Exception:
        logger.exception("Document validation failed.")
        return False, "Could not validate the uploaded document."


def validate_file_signature(data, extension):
    """Perform basic file signature checks."""
    if not data:
        return False

    if extension == "pdf":
        return data.startswith(b"%PDF-")

    if extension == "docx":
        return data.startswith(b"PK")

    if extension in ("txt", "md", "csv"):
        return b"\x00" not in data

    return False


def save_uploaded_document(file):
    """Validate and save a document using a generated filename."""
    valid, details = validate_document_file(file)

    if not valid:
        return {
            "success": False,
            "error": details,
        }

    try:
        file.stream.seek(0)
        data = file.stream.read(MAX_UPLOAD_SIZE + 1)

        if len(data) > MAX_UPLOAD_SIZE:
            return {
                "success": False,
                "error": "Document exceeds the maximum upload size.",
            }

        extension = details["extension"]

        if not validate_file_signature(data, extension):
            return {
                "success": False,
                "error": "The file content does not match its extension.",
            }

        DOCUMENT_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        stored_filename = f"{uuid.uuid4().hex}.{extension}"
        destination = DOCUMENT_UPLOAD_DIR / stored_filename

        destination.write_bytes(data)

        return {
            "success": True,
            "filename": details["filename"],
            "stored_filename": stored_filename,
            "path": str(destination),
            "size": len(data),
            "extension": extension,
        }

    except Exception as error:
        logger.exception("Could not save uploaded document.")

        return {
            "success": False,
            "error": str(error),
        }


def get_document_path(filename):
    """Resolve a stored document safely inside the upload directory."""
    if not filename:
        return None

    safe_name = Path(str(filename)).name
    path = DOCUMENT_UPLOAD_DIR / safe_name

    try:
        resolved_directory = DOCUMENT_UPLOAD_DIR.resolve()
        resolved_path = path.resolve()

        if resolved_path.parent != resolved_directory:
            return None

        return resolved_path if resolved_path.is_file() else None

    except Exception:
        return None


def decode_text(data):
    """Decode text using common encodings."""
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue

    return data.decode("utf-8", errors="replace")


def extract_pdf_text(path):
    """Extract text from a PDF document."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = []

        for page in reader.pages:
            pages.append(page.extract_text() or "")

        return "\n\n".join(pages)

    except Exception as error:
        logger.exception("PDF text extraction failed.")
        raise ValueError(f"Could not extract PDF text: {error}")


def extract_docx_text(path):
    """Extract paragraphs and tables from a DOCX document."""
    try:
        from docx import Document

        document = Document(str(path))
        sections = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                sections.append(text)

        for table in document.tables:
            for row in table.rows:
                cells = [
                    cell.text.strip().replace("\n", " ")
                    for cell in row.cells
                ]

                sections.append(" | ".join(cells))

        return "\n".join(sections)

    except Exception as error:
        logger.exception("DOCX text extraction failed.")
        raise ValueError(f"Could not extract DOCX text: {error}")


def extract_plain_text(path):
    """Extract text from TXT or Markdown documents."""
    data = path.read_bytes()
    return decode_text(data)


def extract_csv_text(path):
    """Extract CSV data into readable text."""
    content = decode_text(path.read_bytes())
    reader = csv.reader(io.StringIO(content))

    rows = []
    max_rows = 10000

    for index, row in enumerate(reader):
        if index >= max_rows:
            rows.append("[Additional CSV rows omitted.]")
            break

        rows.append(" | ".join(cell.strip() for cell in row))

    return "\n".join(rows)


def extract_document_text(filename):
    """Extract text from a previously uploaded document."""
    path = get_document_path(filename)

    if path is None:
        return {
            "success": False,
            "error": "Document not found.",
        }

    extension = get_file_extension(path.name)

    try:
        if extension == "pdf":
            extracted_text = extract_pdf_text(path)

        elif extension == "docx":
            extracted_text = extract_docx_text(path)

        elif extension in ("txt", "md"):
            extracted_text = extract_plain_text(path)

        elif extension == "csv":
            extracted_text = extract_csv_text(path)

        else:
            return {
                "success": False,
                "error": "Unsupported document format.",
            }

        original_length = len(extracted_text)
        truncated = original_length > MAX_DOCUMENT_TEXT_LENGTH

        if truncated:
            extracted_text = extracted_text[:MAX_DOCUMENT_TEXT_LENGTH]

        if not extracted_text.strip():
            return {
                "success": False,
                "error": "No readable text was found in the document.",
            }

        return {
            "success": True,
            "filename": path.name,
            "extension": extension,
            "character_count": len(extracted_text),
            "original_character_count": original_length,
            "text": extracted_text,
            "truncated": truncated,
        }

    except Exception as error:
        logger.exception("Document extraction failed.")

        return {
            "success": False,
            "error": str(error),
        }


def create_document_prompt(extraction, question=None):
    """Create a prompt for AI document analysis."""
    if not isinstance(extraction, dict) or not extraction.get("success"):
        return None

    document_text = extraction.get("text", "").strip()

    if not document_text:
        return None

    question = (
        question.strip()
        if isinstance(question, str) and question.strip()
        else "Analyze this document and explain its important contents."
    )

    filename = extraction.get("filename", "Uploaded document")

    return (
        "You are NOVA, an intelligent document analysis assistant.\n\n"
        f"Document name: {filename}\n\n"
        "DOCUMENT CONTENT:\n"
        "------------------\n"
        f"{document_text}\n"
        "------------------\n\n"
        f"USER REQUEST:\n{question}\n\n"
        "Instructions:\n"
        "- Answer using the supplied document content.\n"
        "- Explain clearly and accurately.\n"
        "- Do not invent information missing from the document.\n"
        "- Mention when the document does not contain the answer.\n"
    )


def get_document_metadata(filename):
    """Return metadata for an uploaded document."""
    path = get_document_path(filename)

    if path is None:
        return None

    try:
        stat = path.stat()

        return {
            "filename": path.name,
            "extension": get_file_extension(path.name),
            "size": stat.st_size,
            "modified": stat.st_mtime,
        }

    except Exception:
        logger.exception("Could not read document metadata.")
        return None


def delete_uploaded_document(filename):
    """Delete a stored document safely."""
    path = get_document_path(filename)

    if path is None:
        return False

    try:
        path.unlink()
        return True

    except Exception:
        logger.exception("Could not delete uploaded document.")
        return False


logger.info("NOVA document processor loaded.")
