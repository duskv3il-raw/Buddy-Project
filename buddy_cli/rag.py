from __future__ import annotations

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from .context import ContextStore

load_dotenv()


class GeminiRAG:
    def __init__(self, context_store: ContextStore, model_name: str = "gemini-3.5-flash") -> None:
        self.context_store = context_store
        self.model_name = model_name
        self.embeddings = None
        self.llm = None
        self.vector_store = None
        self.retriever = None
        self._build_index()

    def _build_index(self) -> None:
        chunks = self.context_store.get_context_window(limit=200)
        documents = [Document(page_content=chunk, metadata={"source": "transcript"}) for chunk in chunks]
        if documents:
            api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
            if api_key:
                self.embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
                self.llm = ChatGoogleGenerativeAI(model=self.model_name, temperature=0)
                self.vector_store = FAISS.from_documents(documents, self.embeddings)
                self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 4})
            else:
                self.retriever = None

    def ask(self, query: str) -> str:
        try:
            if self.retriever is None:
                return self.context_store.find_relevant_context(query)

            docs = self.retriever.invoke(query)
            context = "\n".join(doc.page_content for doc in docs)
            if not context:
                return self.context_store.find_relevant_context(query)
            return f"Relevant context:\n{context}"
        except Exception as exc:  # pragma: no cover
            return f"RAG query failed: {exc}"

    def refresh(self) -> None:
        self._build_index()
