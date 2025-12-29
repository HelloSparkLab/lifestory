#!/usr/bin/env python3
"""
Web 应用界面
使用 Flask 提供 Web 服务，展示传记生成系统
"""

import os
import json
import threading
import time
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, send_file

# 项目目录
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)

# ========================================
# 全局状态
# ========================================

generation_status = {
    "is_running": False,
    "progress": 0,
    "stage": "",
    "current_chapter": 0,
    "current_section": 0,
    "message": "",
    "result": None,
    "error": None
}


# ========================================
# HTML 模板
# ========================================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>人生传记生成系统</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0a0c10;
            --bg-card: #13161c;
            --bg-input: #1c2028;
            --text-primary: #e8eaed;
            --text-secondary: #9aa0a6;
            --accent: #d4a84b;
            --accent-hover: #e8c36b;
            --border: #2d333b;
            --success: #4caf50;
            --error: #f44336;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Noto Serif SC', serif;
            background: var(--bg-dark);
            color: var(--text-primary);
            min-height: 100vh;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 24px;
        }
        
        header {
            text-align: center;
            margin-bottom: 48px;
        }
        
        .logo {
            font-size: 3rem;
            margin-bottom: 16px;
        }
        
        h1 {
            font-size: 2.5rem;
            color: var(--accent);
            font-weight: 400;
            margin-bottom: 8px;
        }
        
        .subtitle {
            color: var(--text-secondary);
            font-size: 1.1rem;
        }
        
        .main-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 32px;
        }
        
        @media (max-width: 900px) {
            .main-grid {
                grid-template-columns: 1fr;
            }
        }
        
        .card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 24px;
        }
        
        .card-title {
            font-size: 1.2rem;
            color: var(--accent);
            margin-bottom: 20px;
            padding-bottom: 12px;
            border-bottom: 1px solid var(--border);
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            color: var(--text-secondary);
            font-size: 0.9rem;
        }
        
        input, textarea, select {
            width: 100%;
            padding: 12px 16px;
            background: var(--bg-input);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 1rem;
            transition: border-color 0.2s;
        }
        
        input:focus, textarea:focus, select:focus {
            outline: none;
            border-color: var(--accent);
        }
        
        textarea {
            min-height: 200px;
            resize: vertical;
        }
        
        .btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 14px 28px;
            background: var(--accent);
            color: var(--bg-dark);
            border: none;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            width: 100%;
        }
        
        .btn:hover {
            background: var(--accent-hover);
            transform: translateY(-2px);
        }
        
        .btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        
        .btn-secondary {
            background: transparent;
            border: 1px solid var(--accent);
            color: var(--accent);
        }
        
        .btn-secondary:hover {
            background: rgba(212, 168, 75, 0.1);
        }
        
        .progress-section {
            margin-top: 24px;
        }
        
        .progress-bar {
            height: 8px;
            background: var(--bg-input);
            border-radius: 4px;
            overflow: hidden;
            margin-bottom: 12px;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--accent), var(--accent-hover));
            width: 0%;
            transition: width 0.3s;
        }
        
        .progress-text {
            display: flex;
            justify-content: space-between;
            font-size: 0.9rem;
            color: var(--text-secondary);
        }
        
        .status-message {
            margin-top: 16px;
            padding: 12px 16px;
            background: var(--bg-input);
            border-radius: 8px;
            font-size: 0.9rem;
        }
        
        .status-message.success {
            border-left: 3px solid var(--success);
        }
        
        .status-message.error {
            border-left: 3px solid var(--error);
        }
        
        .result-section {
            margin-top: 24px;
        }
        
        .result-stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
            margin-bottom: 24px;
        }
        
        .stat-card {
            background: var(--bg-input);
            padding: 16px;
            border-radius: 8px;
            text-align: center;
        }
        
        .stat-value {
            font-size: 1.8rem;
            color: var(--accent);
            font-weight: 500;
        }
        
        .stat-label {
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-top: 4px;
        }
        
        .preview-frame {
            width: 100%;
            height: 400px;
            border: 1px solid var(--border);
            border-radius: 8px;
            background: white;
        }
        
        .file-list {
            max-height: 300px;
            overflow-y: auto;
        }
        
        .file-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 16px;
            background: var(--bg-input);
            border-radius: 8px;
            margin-bottom: 8px;
        }
        
        .file-info {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .file-icon {
            font-size: 1.5rem;
        }
        
        .file-name {
            font-weight: 500;
        }
        
        .file-meta {
            font-size: 0.85rem;
            color: var(--text-secondary);
        }
        
        .file-actions {
            display: flex;
            gap: 8px;
        }
        
        .file-actions a {
            padding: 6px 12px;
            background: transparent;
            border: 1px solid var(--border);
            border-radius: 6px;
            color: var(--text-secondary);
            text-decoration: none;
            font-size: 0.85rem;
            transition: all 0.2s;
        }
        
        .file-actions a:hover {
            border-color: var(--accent);
            color: var(--accent);
        }
        
        .tips {
            margin-top: 24px;
            padding: 16px;
            background: rgba(212, 168, 75, 0.1);
            border: 1px solid rgba(212, 168, 75, 0.3);
            border-radius: 8px;
        }
        
        .tips-title {
            color: var(--accent);
            font-weight: 500;
            margin-bottom: 8px;
        }
        
        .tips-list {
            list-style: none;
            font-size: 0.9rem;
            color: var(--text-secondary);
        }
        
        .tips-list li {
            padding: 4px 0;
        }
        
        .tips-list li::before {
            content: "💡 ";
        }
        
        footer {
            text-align: center;
            margin-top: 60px;
            padding: 24px;
            color: var(--text-muted);
            font-size: 0.9rem;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="logo">📖</div>
            <h1>人生传记生成系统</h1>
            <p class="subtitle">AI 智能生成 · 50万字完整传记</p>
        </header>
        
        <div class="main-grid">
            <!-- 左侧：输入区 -->
            <div>
                <div class="card">
                    <h2 class="card-title">📝 输入信息</h2>
                    
                    <form id="generateForm">
                        <div class="form-group">
                            <label>主人公姓名</label>
                            <input type="text" id="protagonistName" value="于永乐" placeholder="请输入主人公姓名">
                        </div>
                        
                        <div class="form-group">
                            <label>主人公类型</label>
                            <select id="protagonistType">
                                <option value="爸爸">爸爸</option>
                                <option value="妈妈">妈妈</option>
                                <option value="爷爷">爷爷</option>
                                <option value="奶奶">奶奶</option>
                                <option value="自己">自己</option>
                            </select>
                        </div>
                        
                        <div class="form-group">
                            <label>访谈文本</label>
                            <textarea id="interviewText" placeholder="请粘贴访谈记录文本...">我叫于永乐，1966年腊月二十三出生在山东章丘于家庄。那天晚上下大雪，我娘生我的时候，外面雪下得正紧。

于家庄是个小村子，全村都姓于。我们家住在村西头，是三间土坯房。我爹叫于德山，是个老实巴交的庄稼人。我娘姓李，是隔壁村嫁过来的。

我还有两个姐姐，大姐比我大八岁，二姐比我大五岁。从小她们就照顾我，没少操心。</textarea>
                        </div>
                        
                        <div class="form-group">
                            <label>生成章节数</label>
                            <select id="chapterCount">
                                <option value="1">1章（演示）</option>
                                <option value="8">8章（完整）</option>
                            </select>
                        </div>
                        
                        <button type="submit" class="btn" id="generateBtn">
                            🚀 开始生成
                        </button>
                    </form>
                    
                    <!-- 进度显示 -->
                    <div class="progress-section" id="progressSection" style="display: none;">
                        <div class="progress-bar">
                            <div class="progress-fill" id="progressFill"></div>
                        </div>
                        <div class="progress-text">
                            <span id="progressStage">准备中...</span>
                            <span id="progressPercent">0%</span>
                        </div>
                        <div class="status-message" id="statusMessage"></div>
                    </div>
                    
                    <!-- 生成结果 -->
                    <div class="result-section" id="resultSection" style="display: none;">
                        <div class="result-stats">
                            <div class="stat-card">
                                <div class="stat-value" id="resultChapters">0</div>
                                <div class="stat-label">章节</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-value" id="resultSections">0</div>
                                <div class="stat-label">小节</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-value" id="resultWords">0</div>
                                <div class="stat-label">字数</div>
                            </div>
                        </div>
                        
                        <div style="display: flex; gap: 12px;">
                            <a href="#" id="downloadHtml" class="btn" target="_blank">📖 查看电子书</a>
                            <a href="#" id="downloadJson" class="btn btn-secondary" download>📥 下载数据</a>
                        </div>
                    </div>
                    
                    <div class="tips">
                        <div class="tips-title">使用提示</div>
                        <ul class="tips-list">
                            <li>访谈文本越详细，生成的传记内容越丰富</li>
                            <li>建议访谈涵盖童年、求学、工作、家庭等各阶段</li>
                            <li>完整8章生成约需30-60分钟</li>
                            <li>生成过程中请勿关闭页面</li>
                        </ul>
                    </div>
                </div>
            </div>
            
            <!-- 右侧：已生成文件 -->
            <div>
                <div class="card">
                    <h2 class="card-title">📚 已生成的电子书</h2>
                    
                    <div class="file-list" id="fileList">
                        <!-- 动态填充 -->
                    </div>
                </div>
                
                <div class="card" style="margin-top: 24px;">
                    <h2 class="card-title">📊 系统状态</h2>
                    
                    <div class="result-stats">
                        <div class="stat-card">
                            <div class="stat-value" id="totalBooks">0</div>
                            <div class="stat-label">已生成</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="totalWords">0万</div>
                            <div class="stat-label">总字数</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="botStatus">✅</div>
                            <div class="stat-label">系统状态</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <footer>
            人生传记生成系统 v2.0 · Powered by AI
        </footer>
    </div>
    
    <script>
        // 获取元素
        const generateForm = document.getElementById('generateForm');
        const generateBtn = document.getElementById('generateBtn');
        const progressSection = document.getElementById('progressSection');
        const progressFill = document.getElementById('progressFill');
        const progressStage = document.getElementById('progressStage');
        const progressPercent = document.getElementById('progressPercent');
        const statusMessage = document.getElementById('statusMessage');
        const resultSection = document.getElementById('resultSection');
        
        // 加载已生成的文件列表
        async function loadFileList() {
            try {
                const response = await fetch('/api/files');
                const files = await response.json();
                
                const fileList = document.getElementById('fileList');
                
                if (files.length === 0) {
                    fileList.innerHTML = '<p style="color: var(--text-secondary); text-align: center; padding: 40px;">暂无生成的电子书</p>';
                    return;
                }
                
                fileList.innerHTML = files.map(file => `
                    <div class="file-item">
                        <div class="file-info">
                            <span class="file-icon">📖</span>
                            <div>
                                <div class="file-name">${file.name}</div>
                                <div class="file-meta">${file.size} · ${file.time}</div>
                            </div>
                        </div>
                        <div class="file-actions">
                            <a href="/output/${file.name}" target="_blank">查看</a>
                            <a href="/output/${file.name}" download>下载</a>
                        </div>
                    </div>
                `).join('');
                
                // 更新统计
                document.getElementById('totalBooks').textContent = files.length;
            } catch (e) {
                console.error('加载文件列表失败:', e);
            }
        }
        
        // 检查生成状态
        async function checkStatus() {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                
                if (status.is_running) {
                    progressSection.style.display = 'block';
                    progressFill.style.width = status.progress + '%';
                    progressStage.textContent = status.stage;
                    progressPercent.textContent = status.progress + '%';
                    statusMessage.textContent = status.message;
                    statusMessage.className = 'status-message';
                    
                    generateBtn.disabled = true;
                    generateBtn.textContent = '⏳ 生成中...';
                    
                    setTimeout(checkStatus, 1000);
                } else if (status.result) {
                    progressSection.style.display = 'none';
                    resultSection.style.display = 'block';
                    
                    document.getElementById('resultChapters').textContent = status.result.chapters;
                    document.getElementById('resultSections').textContent = status.result.sections;
                    document.getElementById('resultWords').textContent = (status.result.words / 10000).toFixed(1) + '万';
                    
                    document.getElementById('downloadHtml').href = '/output/' + status.result.html_file;
                    document.getElementById('downloadJson').href = '/output/' + status.result.json_file;
                    
                    generateBtn.disabled = false;
                    generateBtn.textContent = '🚀 开始生成';
                    
                    loadFileList();
                } else if (status.error) {
                    progressSection.style.display = 'block';
                    statusMessage.textContent = '❌ ' + status.error;
                    statusMessage.className = 'status-message error';
                    
                    generateBtn.disabled = false;
                    generateBtn.textContent = '🚀 开始生成';
                }
            } catch (e) {
                console.error('检查状态失败:', e);
            }
        }
        
        // 提交生成请求
        generateForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const data = {
                protagonist_name: document.getElementById('protagonistName').value,
                protagonist_type: document.getElementById('protagonistType').value,
                interview_text: document.getElementById('interviewText').value,
                chapter_count: parseInt(document.getElementById('chapterCount').value)
            };
            
            try {
                generateBtn.disabled = true;
                generateBtn.textContent = '⏳ 提交中...';
                resultSection.style.display = 'none';
                
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (result.success) {
                    checkStatus();
                } else {
                    statusMessage.textContent = '❌ ' + result.error;
                    statusMessage.className = 'status-message error';
                    progressSection.style.display = 'block';
                    generateBtn.disabled = false;
                    generateBtn.textContent = '🚀 开始生成';
                }
            } catch (e) {
                console.error('提交失败:', e);
                generateBtn.disabled = false;
                generateBtn.textContent = '🚀 开始生成';
            }
        });
        
        // 初始化
        loadFileList();
        checkStatus();
    </script>
</body>
</html>
'''


# ========================================
# API 路由
# ========================================

@app.route('/')
def index():
    """首页"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/files')
def list_files():
    """列出已生成的文件"""
    files = []
    
    for f in OUTPUT_DIR.glob("*.html"):
        stat = f.stat()
        files.append({
            "name": f.name,
            "size": f"{stat.st_size / 1024:.1f}KB",
            "time": datetime.fromtimestamp(stat.st_mtime).strftime("%m-%d %H:%M")
        })
    
    # 按时间倒序
    files.sort(key=lambda x: x["time"], reverse=True)
    
    return jsonify(files)


@app.route('/api/status')
def get_status():
    """获取生成状态"""
    return jsonify(generation_status)


@app.route('/api/generate', methods=['POST'])
def start_generate():
    """开始生成"""
    global generation_status
    
    if generation_status["is_running"]:
        return jsonify({"success": False, "error": "已有任务在运行"})
    
    data = request.json
    
    # 在后台线程中运行
    thread = threading.Thread(target=run_generation, args=(data,))
    thread.start()
    
    return jsonify({"success": True})


@app.route('/output/<path:filename>')
def serve_output(filename):
    """提供输出文件"""
    return send_file(OUTPUT_DIR / filename)


# ========================================
# 生成逻辑
# ========================================

def run_generation(data):
    """运行生成（后台线程）"""
    global generation_status
    
    generation_status = {
        "is_running": True,
        "progress": 0,
        "stage": "初始化",
        "current_chapter": 0,
        "current_section": 0,
        "message": "准备开始生成...",
        "result": None,
        "error": None
    }
    
    try:
        # 导入生成器
        from advanced_generator import AdvancedBiographyGenerator, GenerationConfig
        from ebook_template_v2 import generate_ebook_html_v2
        
        # 配置
        config = GenerationConfig(
            protagonist_name=data.get("protagonist_name", "于永乐"),
            protagonist_type=data.get("protagonist_type", "爸爸"),
            target_chapters=data.get("chapter_count", 1),
            sections_per_chapter=10
        )
        
        # 创建生成器
        generator = AdvancedBiographyGenerator(config)
        generator.set_interview_text(data.get("interview_text", ""))
        
        # 更新状态的回调
        def update_progress(progress, stage, message):
            generation_status["progress"] = progress
            generation_status["stage"] = stage
            generation_status["message"] = message
        
        # 生成
        update_progress(5, "信息提取", "正在分析访谈内容...")
        result = generator.generate(resume=False)
        
        # 保存
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # HTML
        html = generate_ebook_html_v2(
            book_title=result["title"],
            subtitle=result["subtitle"],
            protagonist_name=result["protagonist"],
            chapters=result["chapters"],
            preface=result["preface"],
            epilogue=result["epilogue"]
        )
        
        html_file = f"biography_{timestamp}.html"
        with open(OUTPUT_DIR / html_file, "w", encoding="utf-8") as f:
            f.write(html)
        
        # JSON
        json_file = f"biography_{timestamp}.json"
        with open(OUTPUT_DIR / json_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        # 完成
        generation_status["is_running"] = False
        generation_status["progress"] = 100
        generation_status["result"] = {
            "chapters": result["metadata"]["total_chapters"],
            "sections": result["metadata"]["total_sections"],
            "words": result["metadata"]["total_words"],
            "html_file": html_file,
            "json_file": json_file
        }
        
    except Exception as e:
        generation_status["is_running"] = False
        generation_status["error"] = str(e)


# ========================================
# 主函数
# ========================================

def main():
    """主函数"""
    import webbrowser
    
    port = 5000
    url = f"http://localhost:{port}"
    
    print("=" * 50)
    print("人生传记生成系统 - Web 界面")
    print("=" * 50)
    print(f"\n🌐 访问地址: {url}")
    print("按 Ctrl+C 停止服务\n")
    
    # 自动打开浏览器
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    
    # 启动服务
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()

