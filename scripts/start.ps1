# RAG API 服务启动脚本 (PowerShell + UV)
# 使用方法: .\scripts\start.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RAG API 服务启动脚本 (UV 管理)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 UV 是否安装
try {
    $uvVersion = uv --version 2>&1
    Write-Host "[✓] UV 版本: $uvVersion" -ForegroundColor Green
} catch {
    Write-Host "[✗] 未检测到 UV，请先安装 UV" -ForegroundColor Red
    Write-Host "安装命令: pip install uv" -ForegroundColor Yellow
    pause
    exit 1
}

# 同步依赖
Write-Host "[检查] 同步依赖包..." -ForegroundColor Yellow
uv sync
if ($LASTEXITCODE -ne 0) {
    Write-Host "[✗] 依赖同步失败" -ForegroundColor Red
    pause
    exit 1
}
Write-Host "[✓] 依赖同步完成" -ForegroundColor Green

Write-Host ""
Write-Host "[启动] 正在启动 FastAPI 服务..." -ForegroundColor Green
Write-Host ""
Write-Host "访问地址:" -ForegroundColor Cyan
Write-Host "  - API 文档: http://localhost:8000/docs" -ForegroundColor White
Write-Host "  - ReDoc:    http://localhost:8000/redoc" -ForegroundColor White
Write-Host "  - 前端演示: 打开 docs/chat-demo.html" -ForegroundColor White
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 使用 UV 启动服务
uv run python -m api.main
