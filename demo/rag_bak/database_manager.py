"""
数据库管理工具

📌 核心功能：
提供向量数据库的重置、清理等管理功能

⚠️ 警告：这些是破坏性操作，会删除所有数据！

💡 使用场景：
1. 测试环境需要清空数据
2. 修改了配置（如距离函数）需要重建
3. 数据混乱需要从头开始
"""
import os
import shutil
from demo.rag_bak import settings


def reset_vector_database():
    """
    重置向量数据库
    
    ⚠️ 警告：此操作会删除以下数据：
    1. ChromaDB 中的所有向量数据
    2. MD5 去重记录文件
    
    🔄 重置流程：
    1. 删除向量数据库目录
    2. 删除 MD5 记录文件
    3. 重新创建必要目录
    
    💡 何时使用：
    - 修改了 Chroma 配置（如距离函数 hnsw:space）后需要重建索引
    - 测试数据有问题需要清空重来
    - 想从头开始构建知识库
    
    ⚙️ 重置后需要做什么：
    1. 重新上传文档到知识库
    2. 测试 RAG 检索功能是否正常
    """
    
    print("=" * 60)
    print("🗑️  向量数据库重置工具")
    print("=" * 60)
    
    # ========== 第一步：删除向量数据库目录 ==========
    if os.path.exists(settings.PERSIST_DIRECTORY):
        print(f"\n📁 正在删除向量数据库目录: {settings.PERSIST_DIRECTORY}")
        shutil.rmtree(settings.PERSIST_DIRECTORY)  # 递归删除目录
        print("✅ 向量数据库目录已删除")
    else:
        print(f"\nℹ️  向量数据库目录不存在: {settings.PERSIST_DIRECTORY}")
    
    # ========== 第二步：删除 MD5 记录文件 ==========
    if os.path.exists(settings.MD5_FILE_PATH):
        print(f"\n📄 正在删除 MD5 记录文件: {settings.MD5_FILE_PATH}")
        os.remove(settings.MD5_FILE_PATH)
        print("✅ MD5 记录文件已删除")
    else:
        print(f"\nℹ️  MD5 记录文件不存在: {settings.MD5_FILE_PATH}")
    
    # ========== 第三步：重新创建必要目录 ==========
    os.makedirs(settings.MD5_DIR, exist_ok=True)
    os.makedirs(settings.PERSIST_DIRECTORY, exist_ok=True)
    
    print("\n" + "=" * 60)
    print("✨ 重置完成！")
    print("=" * 60)
    print("\n💡 下一步:")
    print("   1. 运行 upload_document.py 上传文档到知识库")
    print("   2. 运行 test_rag.py 测试 RAG 检索功能")
    print("=" * 60)


if __name__ == "__main__":
    """
    直接运行此文件时执行重置操作
    
    💡 使用方式：
    python rag/database_manager.py
    
    🔒 安全机制：
    需要手动输入 "yes" 确认，避免误操作
    """
    # 确认操作
    print("⚠️  警告：此操作将永久删除所有向量数据！")
    confirm = input("确定要继续吗？（输入 yes 确认）: ")
    
    if confirm.lower() == "yes":
        reset_vector_database()
    else:
        print("❌ 操作已取消")
