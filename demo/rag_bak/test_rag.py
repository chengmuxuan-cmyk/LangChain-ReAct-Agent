"""
RAG 功能测试脚本
用于测试 RAG 检索和问答功能
"""
from demo.rag_bak.rag_chain import RAGChainBuilder


def main():
    """主函数 - 测试 RAG 问答"""
    print("=" * 60)
    print("🤖 RAG 问答测试")
    print("=" * 60)
    
    # 创建 RAG 链实例（设置相似度阈值为 0.5）
    rag_service = RAGChainBuilder(score_threshold=0.5)
    
    # 测试问题
    question = "什么是RAG？"
    session_id = "test_session_001"
    
    print(f"\n❓ 问题: {question}")
    print(f"📝 会话ID: {session_id}\n")
    
    # 执行查询
    result = rag_service.query(question, session_id)
    
    print(f"\n💡 回答:\n{result}")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
