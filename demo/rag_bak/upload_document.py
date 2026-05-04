"""
文档上传工具
用于将文档上传到 RAG 知识库
"""
from demo.rag_bak.document_processor import DocumentProcessor


def main():
    """主函数 - 演示文档上传"""
    # 创建文档处理器实例
    processor = DocumentProcessor()
    
    # 示例：上传测试文档
    test_content = "这是一个测试文档。RAG (Retrieval-Augmented Generation) 是一种结合信息检索和文本生成的技术。"
    result = processor.upload_document(test_content, "test_doc.txt")
    
    print(result)
    
    # 你可以在这里添加更多文档上传逻辑
    # 例如从文件读取内容并上传
    # with open("your_document.txt", "r", encoding="utf-8") as f:
    #     content = f.read()
    #     result = processor.upload_document(content, "your_document.txt")
    #     print(result)


if __name__ == "__main__":
    main()
