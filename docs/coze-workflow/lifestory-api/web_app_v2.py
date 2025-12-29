#!/usr/bin/env python3
"""
人生传记生成系统 - Web界面 v2.0
功能增强版：实时进度、多章生成、预览编辑
"""

import os
import json
import asyncio
import threading
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, send_from_directory

# 项目路径
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)

# 全局状态
generation_status = {
    "running": False,
    "progress": 0,
    "stage": "",
    "message": "",
    "result": None,
    "error": None
}


# ========================================
# HTML 模板
# ========================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>人生传记生成系统</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #c9a96e;
            --primary-dark: #a08050;
            --bg-dark: #0d0d0d;
            --bg-card: #1a1a1a;
            --text: #e8e8e8;
            --text-muted: #888;
            --border: #333;
            --success: #4ade80;
            --error: #f87171;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Noto Serif SC', serif;
            background: var(--bg-dark);
            color: var(--text);
            min-height: 100vh;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        
        header {
            text-align: center;
            margin-bottom: 60px;
        }
        
        h1 {
            font-size: 2.5rem;
            color: var(--primary);
            margin-bottom: 10px;
            letter-spacing: 0.1em;
        }
        
        .subtitle {
            color: var(--text-muted);
            font-size: 1.1rem;
        }
        
        .card {
            background: var(--bg-card);
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 30px;
            border: 1px solid var(--border);
        }
        
        .card-title {
            font-size: 1.3rem;
            color: var(--primary);
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--border);
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            color: var(--text-muted);
            font-size: 0.9rem;
        }
        
        input, select, textarea {
            width: 100%;
            padding: 12px 16px;
            background: var(--bg-dark);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: var(--text);
            font-family: inherit;
            font-size: 1rem;
        }
        
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: var(--primary);
        }
        
        textarea {
            min-height: 150px;
            resize: vertical;
        }
        
        .btn {
            padding: 14px 28px;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            border: none;
            font-family: inherit;
        }
        
        .btn-primary {
            background: var(--primary);
            color: var(--bg-dark);
        }
        
        .btn-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-2px);
        }
        
        .btn-primary:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }
        
        .btn-secondary {
            background: transparent;
            color: var(--primary);
            border: 1px solid var(--primary);
        }
        
        .btn-secondary:hover {
            background: var(--primary);
            color: var(--bg-dark);
        }
        
        .row {
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
        }
        
        .col {
            flex: 1;
            min-width: 200px;
        }
        
        .progress-container {
            margin: 30px 0;
        }
        
        .progress-bar {
            height: 8px;
            background: var(--border);
            border-radius: 4px;
            overflow: hidden;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--primary), var(--primary-dark));
            border-radius: 4px;
            transition: width 0.3s;
        }
        
        .progress-text {
            display: flex;
            justify-content: space-between;
            margin-top: 10px;
            font-size: 0.9rem;
            color: var(--text-muted);
        }
        
        .status {
            padding: 20px;
            border-radius: 8px;
            margin-top: 20px;
        }
        
        .status.success {
            background: rgba(74, 222, 128, 0.1);
            border: 1px solid var(--success);
        }
        
        .status.error {
            background: rgba(248, 113, 113, 0.1);
            border: 1px solid var(--error);
        }
        
        .results {
            display: none;
        }
        
        .result-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px;
            background: var(--bg-dark);
            border-radius: 8px;
            margin-bottom: 10px;
        }
        
        .result-item .info {
            color: var(--text-muted);
            font-size: 0.9rem;
        }
        
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        
        .stat-item {
            text-align: center;
            padding: 20px;
            background: var(--bg-dark);
            border-radius: 8px;
        }
        
        .stat-value {
            font-size: 2rem;
            color: var(--primary);
            font-weight: 700;
        }
        
        .stat-label {
            color: var(--text-muted);
            font-size: 0.85rem;
            margin-top: 5px;
        }
        
        .files-list {
            margin-top: 20px;
        }
        
        .file-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px;
            background: var(--bg-dark);
            border-radius: 8px;
            margin-bottom: 10px;
        }
        
        .file-item a {
            color: var(--primary);
            text-decoration: none;
        }
        
        .file-item a:hover {
            text-decoration: underline;
        }
        
        footer {
            text-align: center;
            margin-top: 60px;
            color: var(--text-muted);
            font-size: 0.85rem;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .generating {
            animation: pulse 2s infinite;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>人生传记生成系统</h1>
            <p class="subtitle">AI 智能创作 · 50万字完整传记</p>
        </header>
        
        <div class="card">
            <h2 class="card-title">📝 基本设置</h2>
            <div class="row">
                <div class="col">
                    <div class="form-group">
                        <label>主人公姓名</label>
                        <input type="text" id="name" value="于永乐" />
                    </div>
                </div>
                <div class="col">
                    <div class="form-group">
                        <label>称呼类型</label>
                        <select id="type">
                            <option value="爸爸" selected>爸爸</option>
                            <option value="妈妈">妈妈</option>
                            <option value="爷爷">爷爷</option>
                            <option value="奶奶">奶奶</option>
                        </select>
                    </div>
                </div>
                <div class="col">
                    <div class="form-group">
                        <label>生成章节数</label>
                        <select id="chapters">
                            <option value="1" selected>1章（约5万字）</option>
                            <option value="2">2章（约10万字）</option>
                            <option value="4">4章（约20万字）</option>
                            <option value="8">8章（约40万字）</option>
                        </select>
                    </div>
                </div>
            </div>
            
            <div class="form-group">
                <label>访谈文本（可选）</label>
                <textarea id="interview" placeholder="粘贴您的访谈记录...如果没有，系统将使用示例内容生成。"></textarea>
            </div>
            
            <div style="text-align: center; margin-top: 30px;">
                <button class="btn btn-primary" id="generateBtn" onclick="startGenerate()">
                    🚀 开始生成
                </button>
            </div>
        </div>
        
        <div class="card" id="progressCard" style="display: none;">
            <h2 class="card-title">⏳ 生成进度</h2>
            <div class="progress-container">
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill" style="width: 0%"></div>
                </div>
                <div class="progress-text">
                    <span id="progressStage">准备中...</span>
                    <span id="progressPercent">0%</span>
                </div>
            </div>
            <p id="progressMessage" class="generating" style="text-align: center; color: var(--text-muted);"></p>
        </div>
        
        <div class="card results" id="resultsCard">
            <h2 class="card-title">✅ 生成完成</h2>
            
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-value" id="statChapters">0</div>
                    <div class="stat-label">章节</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="statSections">0</div>
                    <div class="stat-label">子节</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="statWords">0</div>
                    <div class="stat-label">总字数</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="statTime">0s</div>
                    <div class="stat-label">耗时</div>
                </div>
            </div>
            
            <div class="files-list" id="filesList">
            </div>
            
            <div style="text-align: center; margin-top: 30px;">
                <button class="btn btn-secondary" onclick="location.reload()">
                    🔄 重新生成
                </button>
            </div>
        </div>
        
        <footer>
            <p>人生传记生成系统 v3.0 · AI 智能创作</p>
        </footer>
    </div>
    
    <script>
        let pollInterval = null;
        
        async function startGenerate() {
            const name = document.getElementById('name').value;
            const type = document.getElementById('type').value;
            const chapters = parseInt(document.getElementById('chapters').value);
            const interview = document.getElementById('interview').value;
            
            // 禁用按钮
            document.getElementById('generateBtn').disabled = true;
            document.getElementById('generateBtn').textContent = '生成中...';
            
            // 显示进度卡片
            document.getElementById('progressCard').style.display = 'block';
            
            // 发起请求
            try {
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, type, chapters, interview })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    // 开始轮询进度
                    pollInterval = setInterval(pollProgress, 1000);
                } else {
                    showError(data.error);
                }
            } catch (error) {
                showError(error.message);
            }
        }
        
        async function pollProgress() {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                
                // 更新进度
                document.getElementById('progressFill').style.width = status.progress + '%';
                document.getElementById('progressStage').textContent = status.stage;
                document.getElementById('progressPercent').textContent = status.progress + '%';
                document.getElementById('progressMessage').textContent = status.message;
                
                // 检查完成
                if (!status.running && status.result) {
                    clearInterval(pollInterval);
                    showResults(status.result);
                }
                
                // 检查错误
                if (status.error) {
                    clearInterval(pollInterval);
                    showError(status.error);
                }
            } catch (error) {
                console.error('Poll error:', error);
            }
        }
        
        function showResults(result) {
            // 隐藏进度
            document.getElementById('progressCard').style.display = 'none';
            
            // 显示结果
            document.getElementById('resultsCard').style.display = 'block';
            
            // 更新统计
            document.getElementById('statChapters').textContent = result.total_chapters;
            document.getElementById('statSections').textContent = result.total_sections;
            document.getElementById('statWords').textContent = formatNumber(result.total_words);
            document.getElementById('statTime').textContent = result.generation_time.toFixed(1) + 's';
            
            // 显示文件列表
            const filesList = document.getElementById('filesList');
            filesList.innerHTML = `
                <div class="file-item">
                    <span>📖 电子书</span>
                    <a href="${result.html_path}" target="_blank">查看 HTML</a>
                </div>
                <div class="file-item">
                    <span>📄 数据文件</span>
                    <a href="${result.json_path}" target="_blank">下载 JSON</a>
                </div>
            `;
        }
        
        function showError(message) {
            document.getElementById('progressCard').innerHTML = `
                <div class="status error">
                    <strong>❌ 生成失败</strong>
                    <p style="margin-top: 10px;">${message}</p>
                </div>
            `;
            document.getElementById('generateBtn').disabled = false;
            document.getElementById('generateBtn').textContent = '🚀 重试';
        }
        
        function formatNumber(num) {
            if (num >= 10000) {
                return (num / 10000).toFixed(1) + '万';
            }
            return num.toLocaleString();
        }
    </script>
</body>
</html>
"""


# ========================================
# API 路由
# ========================================

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/generate', methods=['POST'])
def api_generate():
    global generation_status
    
    if generation_status["running"]:
        return jsonify({"success": False, "error": "已有任务在运行"})
    
    data = request.json
    
    # 启动生成线程
    thread = threading.Thread(target=run_generation, args=(data,))
    thread.start()
    
    return jsonify({"success": True})


@app.route('/api/status')
def api_status():
    return jsonify(generation_status)


@app.route('/output/<path:filename>')
def serve_output(filename):
    return send_from_directory(OUTPUT_DIR, filename)


def run_generation(data):
    """运行生成任务"""
    global generation_status
    
    generation_status = {
        "running": True,
        "progress": 0,
        "stage": "初始化",
        "message": "正在准备生成...",
        "result": None,
        "error": None
    }
    
    try:
        from batch_generator import BatchGenerator, BatchConfig
        
        # 配置
        config = BatchConfig()
        config.protagonist_name = data.get("name", "于永乐")
        config.protagonist_type = data.get("type", "爸爸")
        config.end_chapter = data.get("chapters", 1)
        
        # 进度回调
        def progress_callback(progress, stage, message):
            generation_status["progress"] = progress
            generation_status["stage"] = stage
            generation_status["message"] = message
        
        # 生成
        generator = BatchGenerator(config)
        
        # 使用asyncio运行
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def generate():
            result = await generator.generate_all()
            html_path = generator.save_html(result)
            json_path = generator.save_json(result)
            
            return {
                "total_chapters": result["metadata"]["total_chapters"],
                "total_sections": result["metadata"]["total_sections"],
                "total_words": result["metadata"]["total_words"],
                "generation_time": result["metadata"]["generation_time"],
                "html_path": f"/output/{Path(html_path).name}",
                "json_path": f"/output/{Path(json_path).name}"
            }
        
        result = loop.run_until_complete(generate())
        loop.close()
        
        generation_status["progress"] = 100
        generation_status["stage"] = "完成"
        generation_status["message"] = "生成成功！"
        generation_status["result"] = result
        generation_status["running"] = False
        
    except Exception as e:
        generation_status["error"] = str(e)
        generation_status["running"] = False


# ========================================
# 主函数
# ========================================

if __name__ == "__main__":
    import webbrowser
    
    print("=" * 50)
    print("人生传记生成系统 - Web界面 v2.0")
    print("=" * 50)
    print(f"\n🌐 访问地址: http://localhost:5000\n")
    
    # 自动打开浏览器
    webbrowser.open("http://localhost:5000")
    
    # 启动服务器
    app.run(host="0.0.0.0", port=5000, debug=False)

