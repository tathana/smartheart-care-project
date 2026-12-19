from pathlib import Path
from zipfile import ZipFile
import json
import sys

from docx import Document


def paragraph_record(paragraph, location):
    return {
        "location": location,
        "style": paragraph.style.name if paragraph.style else "",
        "text": paragraph.text,
    }


def main():
    source = Path(sys.argv[1])
    destination = Path(sys.argv[2])
    document = Document(source)

    records = []
    for index, paragraph in enumerate(document.paragraphs, 1):
        records.append(paragraph_record(paragraph, f"paragraph:{index}"))

    for table_index, table in enumerate(document.tables, 1):
        for row_index, row in enumerate(table.rows, 1):
            records.append(
                {
                    "location": f"table:{table_index}:row:{row_index}",
                    "style": table.style.name if table.style else "",
                    "cells": [cell.text for cell in row.cells],
                }
            )

    headers_footers = []
    for section_index, section in enumerate(document.sections, 1):
        for name, container in (
            ("header", section.header),
            ("first_page_header", section.first_page_header),
            ("even_page_header", section.even_page_header),
            ("footer", section.footer),
            ("first_page_footer", section.first_page_footer),
            ("even_page_footer", section.even_page_footer),
        ):
            for paragraph_index, paragraph in enumerate(container.paragraphs, 1):
                if paragraph.text.strip():
                    headers_footers.append(
                        paragraph_record(
                            paragraph,
                            f"section:{section_index}:{name}:{paragraph_index}",
                        )
                    )

    package_flags = {}
    with ZipFile(source) as package:
        names = set(package.namelist())
        package_flags["comments"] = "word/comments.xml" in names
        package_flags["footnotes"] = "word/footnotes.xml" in names
        package_flags["endnotes"] = "word/endnotes.xml" in names
        document_xml = package.read("word/document.xml")
        package_flags["tracked_insertions"] = b"<w:ins" in document_xml
        package_flags["tracked_deletions"] = b"<w:del" in document_xml

    payload = {
        "source": str(source),
        "paragraph_count": len(document.paragraphs),
        "table_count": len(document.tables),
        "inline_shape_count": len(document.inline_shapes),
        "records": records,
        "headers_footers": headers_footers,
        "package_flags": package_flags,
    }
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
