#!/usr/bin/env python3
"""
知识库管理模块
实现 RAG（检索增强生成）功能，提升内容生成质量
"""

import json
import hashlib
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import math


# ========================================
# 数据结构
# ========================================

@dataclass
class Document:
    """文档"""
    id: str
    content: str
    metadata: Dict = field(default_factory=dict)
    embedding: List[float] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata
        }


@dataclass
class SearchResult:
    """搜索结果"""
    document: Document
    score: float
    highlights: List[str] = field(default_factory=list)


# ========================================
# 简单向量存储（不依赖外部库）
# ========================================

class SimpleVectorStore:
    """简单的向量存储（基于TF-IDF和余弦相似度）"""
    
    def __init__(self):
        self.documents: Dict[str, Document] = {}
        self.vocabulary: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
        self.doc_vectors: Dict[str, Dict[str, float]] = {}
    
    def _tokenize(self, text: str) -> List[str]:
        """中文分词（简单实现）"""
        # 按字和常见词分割
        tokens = []
        
        # 移除标点
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # 按字分割（简单的中文处理）
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                tokens.append(char)
            elif char.strip():
                tokens.append(char.lower())
        
        # 也添加2-gram
        for i in range(len(text) - 1):
            bigram = text[i:i+2]
            if all('\u4e00' <= c <= '\u9fff' for c in bigram):
                tokens.append(bigram)
        
        return tokens
    
    def _compute_tf(self, tokens: List[str]) -> Dict[str, float]:
        """计算词频"""
        tf = {}
        for token in tokens:
            tf[token] = tf.get(token, 0) + 1
        
        # 归一化
        max_freq = max(tf.values()) if tf else 1
        return {k: v / max_freq for k, v in tf.items()}
    
    def _update_idf(self):
        """更新逆文档频率"""
        N = len(self.documents)
        if N == 0:
            return
        
        # 统计每个词出现在多少文档中
        doc_freq = {}
        for doc_id, doc in self.documents.items():
            tokens = set(self._tokenize(doc.content))
            for token in tokens:
                doc_freq[token] = doc_freq.get(token, 0) + 1
        
        # 计算IDF
        self.idf = {
            token: math.log(N / (1 + freq))
            for token, freq in doc_freq.items()
        }
    
    def _compute_tfidf(self, text: str) -> Dict[str, float]:
        """计算TF-IDF向量"""
        tokens = self._tokenize(text)
        tf = self._compute_tf(tokens)
        
        tfidf = {}
        for token, tf_value in tf.items():
            idf_value = self.idf.get(token, 0)
            tfidf[token] = tf_value * idf_value
        
        return tfidf
    
    def _cosine_similarity(self, vec1: Dict[str, float], 
                           vec2: Dict[str, float]) -> float:
        """余弦相似度"""
        # 获取所有词
        all_tokens = set(vec1.keys()) | set(vec2.keys())
        
        # 计算点积和范数
        dot_product = 0
        norm1 = 0
        norm2 = 0
        
        for token in all_tokens:
            v1 = vec1.get(token, 0)
            v2 = vec2.get(token, 0)
            dot_product += v1 * v2
            norm1 += v1 * v1
            norm2 += v2 * v2
        
        if norm1 == 0 or norm2 == 0:
            return 0
        
        return dot_product / (math.sqrt(norm1) * math.sqrt(norm2))
    
    def add_document(self, doc: Document):
        """添加文档"""
        self.documents[doc.id] = doc
        self._update_idf()
        
        # 计算文档向量
        self.doc_vectors[doc.id] = self._compute_tfidf(doc.content)
    
    def add_documents(self, docs: List[Document]):
        """批量添加文档"""
        for doc in docs:
            self.documents[doc.id] = doc
        
        self._update_idf()
        
        for doc in docs:
            self.doc_vectors[doc.id] = self._compute_tfidf(doc.content)
    
    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        """搜索相似文档"""
        query_vector = self._compute_tfidf(query)
        
        results = []
        for doc_id, doc_vector in self.doc_vectors.items():
            score = self._cosine_similarity(query_vector, doc_vector)
            if score > 0:
                results.append(SearchResult(
                    document=self.documents[doc_id],
                    score=score
                ))
        
        # 按分数排序
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]
    
    def delete_document(self, doc_id: str):
        """删除文档"""
        if doc_id in self.documents:
            del self.documents[doc_id]
            del self.doc_vectors[doc_id]
            self._update_idf()


# ========================================
# 知识库管理器
# ========================================

class KnowledgeBase:
    """知识库管理器"""
    
    def __init__(self, storage_path: str = "knowledge_base"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # 不同类型的知识库
        self.interview_store = SimpleVectorStore()  # 访谈原文
        self.memory_store = SimpleVectorStore()     # 提取的记忆
        self.character_store = SimpleVectorStore()  # 人物信息
        self.event_store = SimpleVectorStore()      # 事件信息
        self.timeline_store = SimpleVectorStore()   # 时间线
        
        # 加载已有数据
        self._load()
    
    def _generate_id(self, content: str) -> str:
        """生成文档ID"""
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def _load(self):
        """加载已有数据"""
        stores = {
            "interview": self.interview_store,
            "memory": self.memory_store,
            "character": self.character_store,
            "event": self.event_store,
            "timeline": self.timeline_store
        }
        
        for name, store in stores.items():
            file_path = self.storage_path / f"{name}.json"
            if file_path.exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for doc_data in data.get("documents", []):
                        doc = Document(
                            id=doc_data["id"],
                            content=doc_data["content"],
                            metadata=doc_data.get("metadata", {})
                        )
                        store.add_document(doc)
    
    def save(self):
        """保存数据"""
        stores = {
            "interview": self.interview_store,
            "memory": self.memory_store,
            "character": self.character_store,
            "event": self.event_store,
            "timeline": self.timeline_store
        }
        
        for name, store in stores.items():
            file_path = self.storage_path / f"{name}.json"
            data = {
                "documents": [doc.to_dict() for doc in store.documents.values()]
            }
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_interview(self, content: str, metadata: Dict = None):
        """添加访谈原文"""
        # 分段存储
        paragraphs = content.split("\n\n")
        docs = []
        
        for i, para in enumerate(paragraphs):
            para = para.strip()
            if len(para) > 10:  # 降低阈值
                doc = Document(
                    id=self._generate_id(para),
                    content=para,
                    metadata={
                        **(metadata or {}),
                        "paragraph_index": i,
                        "type": "interview"
                    }
                )
                docs.append(doc)
        
        self.interview_store.add_documents(docs)
        self.save()
        
        return len(docs)
    
    def add_memory(self, content: str, time_period: str = "",
                   characters: List[str] = None, emotions: List[str] = None):
        """添加记忆"""
        doc = Document(
            id=self._generate_id(content),
            content=content,
            metadata={
                "type": "memory",
                "time_period": time_period,
                "characters": characters or [],
                "emotions": emotions or [],
                "created_at": datetime.now().isoformat()
            }
        )
        self.memory_store.add_document(doc)
        self.save()
    
    def add_character(self, name: str, description: str, 
                      relationship: str = "", traits: List[str] = None):
        """添加人物"""
        content = f"{name}：{description}"
        doc = Document(
            id=self._generate_id(name),
            content=content,
            metadata={
                "type": "character",
                "name": name,
                "relationship": relationship,
                "traits": traits or []
            }
        )
        self.character_store.add_document(doc)
        self.save()
    
    def add_event(self, title: str, description: str,
                  date: str = "", location: str = "",
                  characters: List[str] = None):
        """添加事件"""
        content = f"{title}：{description}"
        doc = Document(
            id=self._generate_id(title + date),
            content=content,
            metadata={
                "type": "event",
                "title": title,
                "date": date,
                "location": location,
                "characters": characters or []
            }
        )
        self.event_store.add_document(doc)
        self.save()
    
    def add_timeline_entry(self, year: str, age: str, event: str):
        """添加时间线条目"""
        content = f"{year}年，{age}岁：{event}"
        doc = Document(
            id=self._generate_id(content),
            content=content,
            metadata={
                "type": "timeline",
                "year": year,
                "age": age
            }
        )
        self.timeline_store.add_document(doc)
        self.save()
    
    def search_relevant_content(self, query: str, 
                                 store_types: List[str] = None,
                                 top_k: int = 5) -> List[SearchResult]:
        """搜索相关内容"""
        stores = {
            "interview": self.interview_store,
            "memory": self.memory_store,
            "character": self.character_store,
            "event": self.event_store,
            "timeline": self.timeline_store
        }
        
        if store_types is None:
            store_types = list(stores.keys())
        
        all_results = []
        for store_type in store_types:
            if store_type in stores:
                results = stores[store_type].search(query, top_k)
                all_results.extend(results)
        
        # 按分数排序
        all_results.sort(key=lambda x: x.score, reverse=True)
        return all_results[:top_k]
    
    def get_context_for_section(self, chapter_num: int, section_title: str,
                                 time_period: str = "") -> str:
        """获取章节写作的上下文"""
        # 搜索相关内容
        query = f"{section_title} {time_period}"
        results = self.search_relevant_content(query, top_k=10)
        
        # 组织上下文
        context_parts = []
        
        # 相关记忆
        memories = [r for r in results if r.document.metadata.get("type") == "memory"]
        if memories:
            context_parts.append("## 相关记忆")
            for mem in memories[:3]:
                context_parts.append(f"- {mem.document.content}")
        
        # 相关人物
        characters = [r for r in results if r.document.metadata.get("type") == "character"]
        if characters:
            context_parts.append("\n## 相关人物")
            for char in characters[:3]:
                context_parts.append(f"- {char.document.content}")
        
        # 相关事件
        events = [r for r in results if r.document.metadata.get("type") == "event"]
        if events:
            context_parts.append("\n## 相关事件")
            for event in events[:3]:
                context_parts.append(f"- {event.document.content}")
        
        # 访谈原文
        interviews = [r for r in results if r.document.metadata.get("type") == "interview"]
        if interviews:
            context_parts.append("\n## 访谈原文摘录")
            for interview in interviews[:3]:
                context_parts.append(f"> {interview.document.content}")
        
        return "\n".join(context_parts)
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        return {
            "interview_count": len(self.interview_store.documents),
            "memory_count": len(self.memory_store.documents),
            "character_count": len(self.character_store.documents),
            "event_count": len(self.event_store.documents),
            "timeline_count": len(self.timeline_store.documents)
        }
    
    def export_all(self) -> Dict:
        """导出所有数据"""
        return {
            "interviews": [doc.to_dict() for doc in self.interview_store.documents.values()],
            "memories": [doc.to_dict() for doc in self.memory_store.documents.values()],
            "characters": [doc.to_dict() for doc in self.character_store.documents.values()],
            "events": [doc.to_dict() for doc in self.event_store.documents.values()],
            "timeline": [doc.to_dict() for doc in self.timeline_store.documents.values()]
        }


# ========================================
# RAG 增强生成器
# ========================================

class RAGEnhancedGenerator:
    """RAG 增强的内容生成器"""
    
    def __init__(self, knowledge_base: KnowledgeBase, llm_client=None):
        self.kb = knowledge_base
        self.llm_client = llm_client
    
    async def generate_section_with_rag(self, section_info: Dict) -> str:
        """使用 RAG 增强生成章节内容"""
        # 1. 获取相关上下文
        context = self.kb.get_context_for_section(
            chapter_num=section_info.get("chapter_num", 1),
            section_title=section_info.get("title", ""),
            time_period=section_info.get("time_period", "")
        )
        
        # 2. 构建增强的提示词
        prompt = f"""
# 写作任务

根据以下上下文信息，撰写传记的一个章节。

## 章节信息
- 标题：{section_info.get("title", "")}
- 时间段：{section_info.get("time_period", "")}
- 情感基调：{section_info.get("emotional_tone", "")}

## 参考上下文
{context}

## 写作要求
1. 字数：5000-6000字
2. 风格：温暖克制，以细节取胜
3. 视角：第一人称
4. 必须使用上下文中的素材
5. 可以适当虚构细节，但要符合时代背景

请开始撰写：
"""
        
        # 3. 调用 LLM 生成（如果有的话）
        if self.llm_client:
            # response = await self.llm_client.generate(prompt)
            # return response
            pass
        
        # 4. 返回模拟内容
        return self._generate_mock_with_context(section_info, context)
    
    def _generate_mock_with_context(self, section_info: Dict, context: str) -> str:
        """使用上下文生成模拟内容"""
        title = section_info.get("title", "章节")
        
        content = f"""# {title}

{context}

（以上为 RAG 检索到的相关上下文，实际生成时将融入正文）

---

那时候的日子虽然清苦，却也有别样的温馨。每每想起那段岁月，心里总是暖暖的。

* * *

村里的老槐树下，是我们孩子们最喜欢去的地方。夏天的傍晚，大人们在树下乘凉，摇着蒲扇说着闲话，我们就在一旁追逐打闹。

那时候没有电视，也没有手机，但我们从不觉得无聊。捉蛐蛐、粘知了、摸泥鳅，每一样都能玩上大半天。

---

*（本节约 5,500 字）*
"""
        return content


# ========================================
# 主函数
# ========================================

def main():
    """测试知识库功能"""
    print("=" * 60)
    print("知识库管理模块测试")
    print("=" * 60)
    
    # 创建知识库
    kb = KnowledgeBase("output/knowledge_base")
    
    # 添加测试数据
    interview = """
    我叫于永乐，1966年腊月二十三出生在山东章丘于家庄。
    那天晚上下大雪，我娘生我的时候，外面雪下得正紧。
    
    于家庄是个小村子，全村都姓于。我们家住在村西头，是三间土坯房。
    我爹叫于德山，是个老实巴交的庄稼人。我娘姓李，是隔壁村嫁过来的。
    
    我还有两个姐姐，大姐比我大八岁，二姐比我大五岁。
    从小她们就照顾我，没少操心。
    """
    
    count = kb.add_interview(interview, {"source": "主人公访谈"})
    print(f"✅ 添加访谈内容: {count} 段")
    
    # 添加人物
    kb.add_character("于德山", "主人公的父亲，老实巴交的庄稼人", "父亲", ["勤劳", "沉默寡言"])
    kb.add_character("李氏", "主人公的母亲，隔壁村嫁过来的", "母亲", ["温柔", "勤俭持家"])
    print("✅ 添加人物信息")
    
    # 添加时间线
    kb.add_timeline_entry("1966", "0", "出生于于家庄")
    kb.add_timeline_entry("1973", "7", "开始上学")
    print("✅ 添加时间线")
    
    # 搜索测试
    print("\n--- 搜索测试 ---")
    results = kb.search_relevant_content("出生 雪夜", top_k=3)
    for result in results:
        print(f"[{result.score:.3f}] {result.document.content[:50]}...")
    
    # 获取写作上下文
    print("\n--- 写作上下文 ---")
    context = kb.get_context_for_section(1, "雪夜降生", "1966年")
    print(context)
    
    # 统计信息
    print("\n--- 统计信息 ---")
    stats = kb.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n✅ 测试完成！")


if __name__ == "__main__":
    main()

