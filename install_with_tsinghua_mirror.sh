#!/bin/bash

# 低空空域风险评估系统 - 使用清华镜像源安装依赖
# Bash脚本 - Linux/macOS系统使用

echo "=========================================="
echo "低空空域风险评估系统 - 依赖安装"
echo "使用清华大学镜像源"
echo "=========================================="
echo ""

# 设置pip镜像源为清华
echo "[1/4] 配置pip清华镜像源..."
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
if [ $? -eq 0 ]; then
    echo "✓ pip清华镜像源配置成功"
else
    echo "⚠ pip镜像源配置失败，将继续尝试安装"
fi
echo ""

# 升级pip
echo "[2/4] 升级pip到最新版本..."
python3 -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
if [ $? -eq 0 ]; then
    echo "✓ pip升级成功"
else
    echo "⚠ pip升级失败，继续安装依赖"
fi
echo ""

# 安装依赖
echo "[3/4] 安装项目依赖包..."
echo "这可能需要几分钟时间，请耐心等待..."
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ 所有依赖安装成功！"
else
    echo ""
    echo "⚠ 部分依赖安装可能失败，请检查错误信息"
fi
echo ""

# 验证安装
echo "[4/4] 验证关键依赖安装..."
echo ""

packages=("flask" "numpy" "pandas" "torch" "transformers" "chromadb")
all_ok=true

for pkg in "${packages[@]}"; do
    result=$(python3 -c "import $pkg; print($pkg.__version__)" 2>&1)
    if [ $? -eq 0 ]; then
        echo "✓ $pkg 已安装 (版本: $result)"
    else
        echo "✗ $pkg 未安装或安装失败"
        all_ok=false
    fi
done

echo ""
echo "=========================================="
if [ "$all_ok" = true ]; then
    echo "安装完成！所有关键依赖已就绪"
else
    echo "安装完成，但部分依赖可能需要手动检查"
fi
echo "=========================================="
echo ""
echo "下一步："
echo "1. 配置API密钥：复制 .env.example 为 .env 并填写密钥"
echo "2. 启动系统：运行 python3 main.py"
echo ""
