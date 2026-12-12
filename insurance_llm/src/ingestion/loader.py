from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, TextLoader


def load_documents(folder_path):
    documents = []

    for file in sorted(Path(folder_path).rglob("*")):
        if not file.is_file():
            continue

        try:
            if file.suffix.lower() == ".pdf":
                loader = PyPDFLoader(str(file))

            elif file.suffix.lower() == ".txt":
                if file.with_suffix(".pdf").exists():
                    continue

                loader = TextLoader(str(file), encoding="utf-8")

            else:
                continue

            docs = loader.load()

            if not docs:
                raise ValueError("No content extracted")

            for doc in docs:
                doc.metadata["source"] = str(file)

            documents.extend(docs)
            print(f"Loaded: {file.name}")

        except Exception as e:
            print(f"Failed: {file.name}: {e}")

    return documents
