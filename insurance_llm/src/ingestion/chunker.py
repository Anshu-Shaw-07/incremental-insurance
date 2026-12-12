from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(documents, chunk_size=800, chunk_overlap=100):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    chunks = splitter.split_documents(documents)

    print("Total chunks:", len(chunks))

    return chunks

from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(documents, chunk_size=800, chunk_overlap=100):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    chunks = splitter.split_documents(documents)

    return chunks


if __name__ == "__main__":

    from src.ingestion.loader import load_documents

    documents = load_documents("data/raw")

    # Configuration 1
    chunks1 = split_documents(documents, 500, 50)

    # Configuration 2
    chunks2 = split_documents(documents, 1000, 150)

    print("\nConfiguration 1 (500, 50)")
    print("Total chunks:", len(chunks1))

    print("\nConfiguration 2 (1000, 150)")
    print("Total chunks:", len(chunks2))

    # Inspect three chunks
    for i, chunk in enumerate(chunks2[:3]):
        print(f"\nChunk {i + 1}")
        print("Length:", len(chunk.page_content))
        print("Text:", chunk.page_content)

