#!/bin/bash
# 沪深300多因子选股策略 - 快速运行脚本

echo "=========================================="
echo "  沪深300多因子选股策略"
echo "  JPMorgan量化研究项目复现"
echo "=========================================="
echo ""

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.7+"
    exit 1
fi

echo "1. 检查依赖包..."
pip install -r requirements.txt -q

echo "2. 创建必要目录..."
mkdir -p data results figures

echo "3. 运行策略..."
python main.py

echo ""
echo "=========================================="
echo "  策略运行完成！"
echo "=========================================="
echo ""
echo "输出文件位置："
echo "  - 因子分析: ./results/"
echo "  - 回测结果: ./results/returns_*.csv"
echo "  - 可视化图表: ./figures/"
echo ""
