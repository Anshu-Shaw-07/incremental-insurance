import json
from pathlib import Path


def normalize_metadata(documents):

    with open("data/metadata/document_metadata.json", encoding="utf-8") as f:
        metadata_list = json.load(f)

    metadata_map = {
        item["document_id"]: item
        for item in metadata_list
    }

    for doc in documents:

        source = doc.metadata.get("source", "")

        document_id = Path(source.replace("\\", "/")).stem.split("_")[0]

        extra = metadata_map.get(document_id)

        if extra is None:
            raise ValueError(f"Metadata not found: {document_id}")

        for key, value in extra.items():
            if value is not None and key not in ("file_pdf", "file_txt_mirror"):
                doc.metadata[key] = value

        page = doc.metadata.get("page", 0)

        doc.metadata["source"] = source
        doc.metadata["page"] = page + 1 if isinstance(page, int) else 1

    return documents