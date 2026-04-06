# 低空空域风险评估系统 - 使用清华镜像源安装依赖
# PowerShell脚本 - Windows系统使用

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "低空空域风险评估系统 - 依赖安装" -ForegroundColor Cyan
Write-Host "使用清华大学镜像源" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 设置pip镜像源为清华
Write-Host "[1/4] 配置pip清华镜像源..." -ForegroundColor Yellow
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ pip清华镜像源配置成功" -ForegroundColor Green
} else {
    Write-Host "⚠ pip镜像源配置失败，将继续尝试安装" -ForegroundColor Yellow
}
Write-Host ""

# 升级pip
Write-Host "[2/4] 升级pip到最新版本..." -ForegroundColor Yellow
python -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ pip升级成功" -ForegroundColor Green
} else {
    Write-Host "⚠ pip升级失败，继续安装依赖" -ForegroundColor Yellow
}
Write-Host ""

# 安装依赖
Write-Host "[3/4] 安装项目依赖包..." -ForegroundColor Yellow
Write-Host "这可能需要几分钟时间，请耐心等待..." -ForegroundColor Gray
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✓ 所有依赖安装成功！" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "⚠ 部分依赖安装可能失败，请检查错误信息" -ForegroundColor Yellow
}
Write-Host ""

# 验证安装
Write-Host "[4/4] 验证关键依赖安装..." -ForegroundColor Yellow
Write-Host ""

$packages = @("flask", "numpy", "pandas", "torch", "transformers", "chromadb")
$all_ok = $true

foreach ($pkg in $packages) {
    $result = python -c "import $pkg; print($pkg.__version__)" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ $pkg 已安装 (版本: $result)" -ForegroundColor Green
    } else {
        Write-Host "✗ $pkg 未安装或安装失败" -ForegroundColor Red
        $all_ok = $false
    }
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
if ($all_ok) {
    Write-Host "安装完成！所有关键依赖已就绪" -ForegroundColor Green
} else {
    Write-Host "安装完成，但部分依赖可能需要手动检查" -ForegroundColor Yellow
}
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "下一步：" -ForegroundColor Cyan
Write-Host "1. 配置API密钥：复制 .env.example 为 .env 并填写密钥" -ForegroundColor White
Write-Host "2. 启动系统：运行 python main.py" -ForegroundColor White
Write-Host ""
