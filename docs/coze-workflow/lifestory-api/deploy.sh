#!/bin/bash
# ============================================
# 人生传记生成系统 - 一键部署脚本
# ============================================

set -e

echo "============================================"
echo "🚀 人生传记生成系统 - 一键部署"
echo "============================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查Python版本
echo "📌 检查Python版本..."
if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "❌ 未找到Python，请先安装Python 3.8+"
    exit 1
fi

PYTHON_VERSION=$($PYTHON -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "   Python版本: $PYTHON_VERSION"

# 创建虚拟环境（可选）
if [ ! -d "venv" ]; then
    echo ""
    echo "📌 创建虚拟环境..."
    $PYTHON -m venv venv
fi

# 激活虚拟环境
echo "📌 激活虚拟环境..."
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null || true

# 安装依赖
echo ""
echo "📌 安装依赖..."
pip install -q httpx flask rich pydantic 2>/dev/null || pip install httpx flask rich pydantic

# 创建输出目录
mkdir -p output
mkdir -p logs

# 运行测试
echo ""
echo "📌 运行系统测试..."
$PYTHON test_suite.py

# 选择运行模式
echo ""
echo "============================================"
echo "选择运行模式:"
echo "  1. 生成第一章演示 (推荐)"
echo "  2. 启动Web界面"
echo "  3. 生成完整8章"
echo "  4. 退出"
echo "============================================"
read -p "请输入选项 (1-4): " choice

case $choice in
    1)
        echo ""
        echo "🎯 开始生成第一章..."
        $PYTHON final_product.py
        ;;
    2)
        echo ""
        echo "🌐 启动Web界面..."
        $PYTHON web_app_v2.py
        ;;
    3)
        echo ""
        echo "📚 开始生成完整8章..."
        $PYTHON batch_generator.py --chapters 8
        ;;
    4)
        echo "👋 再见！"
        exit 0
        ;;
    *)
        echo "❌ 无效选项"
        exit 1
        ;;
esac

echo ""
echo "✅ 完成！"

