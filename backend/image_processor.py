"""
NOVA AI 2.0
File: backend/image_processor.py

Image processing:
- Image upload and validation
- Secure image storage
- Image resizing and optimization
- Base64 encoding for Ollama vision
- Image analysis
- Image metadata and deletion
"""

import base64
import io
import uuid

from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.config import (
    IMAGE_UPLOAD_DIR,
    IMAGE_ANALYSIS_ENABLED,
    IMAGE_MAX_SIZE_MB,
    MAX_IMAGE_PIXELS,
    MAX_IMAGE_DIMENSION,
    ALLOWED_IMAGE_EXTENSIONS,
    logger,
)


MAX_IMAGE_BYTES = int(IMAGE_MAX_SIZE_MB * 1024 * 1024)


def get_image_extension(filename):
    """Return a lowercase image extension."""
    return Path(filename).suffix.lower().lstrip(".")


def is_allowed_image(filename):
    """Check whether the image extension is supported."""
    return get_image_extension(filename) in ALLOWED_IMAGE_EXTENSIONS


def validate_image_file(file):
    """Validate image size, extension, format and dimensions."""
    if file is None:
        return False, "No image was provided."

    filename = Path(file.filename or "").name

    if not filename:
        return False, "Invalid image filename."

    extension = get_image_extension(filename)

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return False, "Unsupported image format."

    try:
        file.stream.seek(0, 2)
        size = file.stream.tell()
        file.stream.seek(0)

        if size <= 0:
            return False, "The image file is empty."

        if size > MAX_IMAGE_BYTES:
            return False, "Image exceeds the maximum allowed size."

        data = file.stream.read(MAX_IMAGE_BYTES + 1)
        file.stream.seek(0)

        if len(data) > MAX_IMAGE_BYTES:
            return False, "Image exceeds the maximum allowed size."

        with Image.open(io.BytesIO(data)) as image:
            image_format = (image.format or "").lower()
            format_extensions = {
                "jpeg": {"jpg", "jpeg"},
                "png": {"png"},
                "webp": {"webp"},
                "gif": {"gif"},
                "bmp": {"bmp"},
            }

            if extension not in format_extensions.get(image_format, set()):
                return False, "Image content does not match its extension."

            width, height = image.size

            if width <= 0 or height <= 0:
                return False, "Invalid image dimensions."

            if width * height > MAX_IMAGE_PIXELS:
                return False, "Image dimensions exceed the allowed pixel limit."

            if max(width, height) > MAX_IMAGE_DIMENSION * 4:
                return False, "Image dimensions are too large."

            image.verify()

        return True, {
            "filename": filename,
            "extension": extension,
            "size": size,
        }

    except UnidentifiedImageError:
        return False, "The uploaded file is not a valid image."

    except Exception:
        logger.exception("Image validation failed.")
        return False, "Could not validate the image."


def get_image_path(filename):
    """Resolve an image safely inside the image upload directory."""
    if not filename:
        return None

    safe_name = Path(str(filename)).name
    path = IMAGE_UPLOAD_DIR / safe_name

    try:
        directory = IMAGE_UPLOAD_DIR.resolve()
        resolved = path.resolve()

        if resolved.parent != directory:
            return None

        return resolved if resolved.is_file() else None

    except Exception:
        return None


def save_uploaded_image(file):
    """Validate and save an uploaded image."""
    valid, details = validate_image_file(file)

    if not valid:
        return {
            "success": False,
            "error": details,
        }

    try:
        file.stream.seek(0)
        data = file.stream.read(MAX_IMAGE_BYTES + 1)

        if len(data) > MAX_IMAGE_BYTES:
            return {
                "success": False,
                "error": "Image exceeds the maximum allowed size.",
            }

        IMAGE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        extension = details["extension"]
        stored_filename = f"{uuid.uuid4().hex}.{extension}"
        destination = IMAGE_UPLOAD_DIR / stored_filename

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
        logger.exception("Could not save uploaded image.")

        return {
            "success": False,
            "error": str(error),
        }


def prepare_image_for_ollama(image_path):
    """Convert an uploaded image into an optimized Base64 JPEG."""
    path = get_image_path(image_path)

    if path is None:
        return {
            "success": False,
            "error": "Image not found.",
        }

    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            image.load()

            if image.width * image.height > MAX_IMAGE_PIXELS:
                return {
                    "success": False,
                    "error": "Image exceeds the allowed pixel limit.",
                }

            image.thumbnail(
                (MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION),
                Image.Resampling.LANCZOS,
            )

            if image.mode in ("RGBA", "LA"):
                rgba = image.convert("RGBA")
                background = Image.new("RGB", rgba.size, "white")
                background.paste(rgba, mask=rgba.getchannel("A"))
                image = background
            else:
                image = image.convert("RGB")

            buffer = io.BytesIO()

            image.save(
                buffer,
                format="JPEG",
                quality=88,
                optimize=True,
            )

            encoded = base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

            return {
                "success": True,
                "image": encoded,
                "mime_type": "image/jpeg",
                "width": image.width,
                "height": image.height,
            }

    except Exception as error:
        logger.exception("Image preparation failed.")

        return {
            "success": False,
            "error": str(error),
        }


def analyze_image(image_path, question=None, history=None,
                  response_language="auto", memories=None):
    """Analyze an image using the NOVA AI engine."""
    if not IMAGE_ANALYSIS_ENABLED:
        return {
            "success": False,
            "error": "Image analysis is disabled.",
        }

    prepared = prepare_image_for_ollama(image_path)

    if not prepared.get("success"):
        return prepared

    from backend.ai_engine import generate_response

    question = (
        question.strip()
        if isinstance(question, str) and question.strip()
        else "Describe this image in detail."
    )

    result = generate_response(
        message=question,
        history=history,
        response_language=response_language,
        memories=memories,
        images=[prepared["image"]],
    )

    if isinstance(result, dict):
        return result

    return {
        "success": True,
        "response": str(result),
    }


def get_image_metadata(filename):
    """Return metadata for an uploaded image."""
    path = get_image_path(filename)

    if path is None:
        return None

    try:
        stat = path.stat()

        with Image.open(path) as image:
            width, height = image.size
            image_format = image.format

        return {
            "filename": path.name,
            "extension": get_image_extension(path.name),
            "format": image_format,
            "width": width,
            "height": height,
            "size": stat.st_size,
            "modified": stat.st_mtime,
        }

    except Exception:
        logger.exception("Could not read image metadata.")
        return None


def delete_uploaded_image(filename):
    """Delete an uploaded image safely."""
    path = get_image_path(filename)

    if path is None:
        return False

    try:
        path.unlink()
        return True

    except Exception:
        logger.exception("Could not delete uploaded image.")
        return False


logger.info("NOVA image processor loaded.")
