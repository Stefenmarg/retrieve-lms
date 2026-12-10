from core.config import settings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# This splitter used the structure of the paragraphs since it attempts
# to keep larger units of text intact and if a unit exceeds the chunk size,
# it gets moves to the next chunk. This process continues down to the word
# level if necessary.
# https://docs.langchain.com/oss/python/integrations/splitters
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.rag_chunk_size, chunk_overlap=settings.rag_chunk_overlap
)


def chunk_document(document: str):
    texts = text_splitter.split_text(document)
    for text in texts:
        print(text)
