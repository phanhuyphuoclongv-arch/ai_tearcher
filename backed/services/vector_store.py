import os
import time
import uuid
from typing import List, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import Chroma
from langchain.docstore.document import Document
from config import settings


class VectorStoreService:
    """向量数据库服务"""
    
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        self.persist_directory = settings.VECTOR_DB_PATH
        
        # 确保目录存在
        os.makedirs(self.persist_directory, exist_ok=True)
    
    def create_vector_store(self, documents: List[Document], collection_name: str) -> str:
        """创建向量存储"""
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            collection_name=collection_name,
            persist_directory=self.persist_directory
        )
        vector_store.persist()
        return collection_name
    
    def get_vector_store(self, collection_name: str) -> Chroma:
        """获取向量存储"""
        return Chroma(
            collection_name=collection_name,
            embedding_function=self.embeddings,
            persist_directory=self.persist_directory
        )
    
    def similarity_search(
        self, 
        query: str, 
        collection_name: str, 
        k: int = 3
    ) -> List[Document]:
        """相似度搜索"""
        vector_store = self.get_vector_store(collection_name)
        return vector_store.similarity_search(query, k=k)
    
    def delete_collection(self, collection_name: str):
        """删除集合"""
        # Chroma删除集合的实现
        pass


class DocumentProcessor:
    """文档处理服务"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len,
        )
    
    def process_text(self, text: str, metadata: dict = None) -> List[Document]:
        """处理文本"""
        chunks = self.text_splitter.split_text(text)
        documents = [
            Document(page_content=chunk, metadata=metadata or {})
            for chunk in chunks
        ]
        return documents
    
    def process_pdf(self, file_path: str, metadata: dict = None) -> List[Document]:
        """处理PDF文件"""
        from pypdf import PdfReader
        
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        
        return self.process_text(text, metadata)
    
    def process_docx(self, file_path: str, metadata: dict = None) -> List[Document]:
        """处理Word文档"""
        from docx import Document as DocxDocument
        
        doc = DocxDocument(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        
        return self.process_text(text, metadata)
    
    def process_markdown(self, file_path: str, metadata: dict = None) -> List[Document]:
        """处理Markdown文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return self.process_text(text, metadata)


# 全局实例
vector_store_service = VectorStoreService()
document_processor = DocumentProcessor()
