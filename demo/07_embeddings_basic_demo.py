"""
简单的 Embeddings 使用示例

本文件提供了一个简洁的 Embeddings 入门示例，展示了从初始化到实际应用的完整流程。

学习目标：
=========
1. 如何初始化 OpenAI Embeddings 模型
2. 如何将单个文本转换为向量（embed_query）
3. 如何批量转换多个文本（embed_documents）
4. 如何使用余弦相似度计算文本之间的语义相似性
5. 如何构建一个简单的语义搜索功能

前置要求：
=========
- 已安装依赖: uv add langchain-openai numpy python-dotenv
- 已在 .env 文件中配置 OPENAI_API_KEY
- 有可用的网络连接访问 OpenAI API

运行方式：
=========
python simple_embeddings_example.py
"""

# 导入操作系统模块，用于检查环境变量
import os

# 从 dotenv 导入环境变量加载工具
from dotenv import load_dotenv

# ==================== 加载环境变量 ====================
# 加载 .env 文件中的配置
load_dotenv()

# ==================== 检查 API Key 是否配置 ====================
# 在运行之前，先检查是否已正确配置 OPENAI_API_KEY
# 这是一个良好的编程习惯，可以避免运行时错误
if not os.getenv("OPENAI_API_KEY"):
    print("⚠️  警告: 未找到 OPENAI_API_KEY")
    print("\n请先在 .env 文件中添加:")
    print("OPENAI_API_KEY=your_api_key_here")
    print("\n或者在代码中临时设置:")
    print("os.environ['OPENAI_API_KEY'] = 'your_api_key'")
    # 如果没有 API Key，直接退出程序
    exit(1)

# ==================== 导入核心库 ====================
# 只有在确认有 API Key 后才导入，避免不必要的错误
from langchain_openai import OpenAIEmbeddings  # OpenAI Embeddings 封装类
import numpy as np  # 用于数值计算（余弦相似度）


def main():
    """
    主函数：演示 Embeddings 的完整使用流程
    
    流程概览：
    1. 初始化 Embeddings 模型
    2. 单个文本嵌入
    3. 批量文本嵌入
    4. 计算文本相似度
    5. 按相关性排序
    """
    
    # 打印标题，分隔线使输出更清晰
    print("="*80)
    print("LangChain Embeddings 简单示例")
    print("="*80)
    
    # ==================== 步骤 1: 初始化 Embeddings ====================
    print("\n📌 步骤 1: 初始化 Embeddings")
    
    # 创建 OpenAI Embeddings 实例
    # model 参数指定使用的模型版本
    # text-embedding-3-small 是推荐的选择，性价比高
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    print("✅ Embeddings 模型已加载")
    
    # ==================== 步骤 2: 单个文本嵌入 ====================
    print("\n📌 步骤 2: 单个文本嵌入")
    
    # 准备要转换的文本
    text = "人工智能是未来的发展方向"
    
    # embed_query() 方法将单个查询文本转换为向量
    # 返回一个浮点数列表，长度为 1536（对于 small 模型）
    vector = embeddings.embed_query(text)
    
    # 显示结果信息
    print(f"文本: {text}")
    print(f"向量维度: {len(vector)}")  # 应该是 1536
    print(f"前5个值: {[f'{v:.4f}' for v in vector[:5]]}")  # 显示前5个值，保留4位小数
    
    # ==================== 步骤 3: 批量文本嵌入 ====================
    print("\n📌 步骤 3: 批量文本嵌入")
    
    # 准备多个文本
    texts = [
        "机器学习让计算机更智能",
        "深度学习是机器学习的子领域",
        "自然语言处理用于理解文本",
        "今天天气真好",
        "我喜欢吃苹果"
    ]
    
    # embed_documents() 方法批量转换多个文档
    # 返回一个二维数组：[[向量1], [向量2], ..., [向量N]]
    # 批量处理比逐个调用更高效（减少网络往返）
    vectors = embeddings.embed_documents(texts)
    
    # 显示处理结果
    print(f"共处理 {len(texts)} 个文本")
    print(f"每个向量维度: {len(vectors[0])}")  # 应该也是 1536
    
    # ==================== 步骤 4: 计算文本相似度 ====================
    print("\n📌 步骤 4: 计算文本相似度")
    
    # 定义余弦相似度函数
    # 余弦相似度衡量两个向量之间的夹角余弦值
    # 公式: cos(θ) = A·B / (||A|| * ||B||)
    # 取值范围: -1 到 1
    #   - 1: 完全相同（方向一致）
    #   - 0: 正交（无关）
    #   - -1: 完全相反
    def cosine_similarity(a, b):
        """
        计算两个向量的余弦相似度
        
        参数:
            a: 向量 A（一维数组）
            b: 向量 B（一维数组）
        
        返回:
            相似度分数（-1 到 1 之间的浮点数）
        """
        # np.dot(a, b): 计算点积（对应元素相乘后求和）
        # np.linalg.norm(a): 计算向量 A 的模（长度）
        # np.linalg.norm(b): 计算向量 B 的模
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    # 准备查询文本
    query_text = "我想学习 AI 技术"
    
    # 将查询文本转换为向量
    query_vector = embeddings.embed_query(query_text)
    
    # 显示查询信息
    print(f"\n查询: '{query_text}'\n")
    
    # 计算查询与每个文档的相似度
    similarities = []  # 存储 (文档, 相似度) 元组的列表
    for text, vec in zip(texts, vectors):
        # 计算当前文档与查询的余弦相似度
        sim = cosine_similarity(query_vector, vec)
        # 添加到列表
        similarities.append((text, sim))
        # 实时显示结果
        print(f"相似度 {sim:.4f} - {text}")
    
    # ==================== 步骤 5: 按相关性排序 ====================
    print("\n📌 步骤 5: 按相关性排序")
    
    # 使用 sort() 方法按相似度从高到低排序
    # key=lambda x: x[1] 表示按元组的第二个元素（相似度）排序
    # reverse=True 表示降序排列（从高到低）
    similarities.sort(key=lambda x: x[1], reverse=True)
    
    # 显示排序后的结果
    # enumerate(similarities, 1) 从 1 开始编号
    for rank, (text, sim) in enumerate(similarities, 1):
        print(f"{rank}. [{sim:.4f}] {text}")
    
    # 分析结果
    print("\n💡 结果分析:")
    print(f"- 最相关的文档: '{similarities[0][0]}' (相似度: {similarities[0][1]:.4f})")
    print(f"- 最不相关的文档: '{similarities[-1][0]}' (相似度: {similarities[-1][1]:.4f})")
    print("- 注意：'今天天气真好' 和 '我喜欢吃苹果' 与 AI 主题无关，相似度应该较低")
    
    # 打印完成信息
    print("\n" + "="*80)
    print("✅ 示例运行完成！")
    print("="*80)


# ==================== 程序入口 ====================
if __name__ == "__main__":
    try:
        # 调用主函数执行示例
        main()
    except Exception as e:
        # 捕获并显示错误信息
        print(f"\n❌ 错误: {e}")
        print("\n请检查:")
        print("1. OPENAI_API_KEY 是否正确配置")
        print("2. 网络连接是否正常")
        print("3. API 账户是否有余额")
        print("4. 是否已安装所需依赖: uv add langchain-openai numpy python-dotenv")
