import textwrap


def _pdf_escape(text: str) -> str:
    # Normalize non-ASCII characters safely for Type1 Helvetica fallback while preserving readability
    ascii_safe = text.encode("latin-1", "replace").decode("latin-1")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_health_summary_pdf(
    *,
    title: str,
    subtitle: str,
    sections: list[tuple[str, list[str]]],
    disclaimer: str,
) -> bytes:
    """Generate a clean, multi-page PDF 1.4 document with zero external dependencies."""
    lines: list[tuple[str, int, bool]] = []  # (text, font_size, is_bold)
    lines.append((title, 16, True))
    lines.append((subtitle, 10, False))
    lines.append(("-" * 86, 9, False))

    for sec_title, sec_lines in sections:
        lines.append(("", 8, False))
        lines.append((sec_title, 12, True))
        for raw in sec_lines:
            wrapped = textwrap.wrap(raw, width=84) or [""]
            for w in wrapped:
                lines.append((w, 10, False))

    lines.append(("", 8, False))
    lines.append(("-" * 86, 9, False))
    for w in textwrap.wrap(disclaimer, width=88):
        lines.append((w, 8, False))

    # Paginate into 48 lines per page
    pages_lines: list[list[tuple[str, int, bool]]] = []
    chunk: list[tuple[str, int, bool]] = []
    for item in lines:
        chunk.append(item)
        if len(chunk) >= 48:
            pages_lines.append(chunk)
            chunk = []
    if chunk:
        pages_lines.append(chunk)

    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: list[int] = []
    pages_placeholder_id = add_obj(b"")  # placeholder for /Pages

    for p_lines in pages_lines:
        stream_cmds = ["BT"]
        y = 750
        for text, size, bold in p_lines:
            font_ref = "/F2" if bold else "/F1"
            stream_cmds.append(f"{font_ref} {size} Tf")
            stream_cmds.append(f"1 0 0 1 50 {y} Tm")
            stream_cmds.append(f"({_pdf_escape(text)}) Tj")
            y -= max(13, size + 4)
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
            f"/MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_placeholder_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R >>".encode("ascii"))

    # Assemble PDF with xref
    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)
