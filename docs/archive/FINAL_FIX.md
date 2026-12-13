# 最终解决方案 - 服务器运行旧代码

> 历史记录。当前 Dashboard 启动、端口和重启命令见 [Dashboard Quick Start](../../README_FASTAPI.md#quick-start)。

## 问题确认
服务器只注册了 `/` 和 `/api/day`，没有 `/api/status`，说明运行的是旧代码。

## 解决步骤（按顺序执行）

### 1. 完全停止服务器
在运行服务器的终端窗口按 `Ctrl+C`，或者运行：
```powershell
# Press Ctrl+C in this Dashboard's server terminal.
```

### 2. 删除所有缓存
```powershell
# PowerShell
Get-ChildItem -Path . -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force
Get-ChildItem -Path . -Recurse -Filter "*.pyc" | Remove-Item -Force
```

或者运行：
```bash
.\restart_server.ps1
```

### 3. 验证代码
运行：
```bash
python -m tools.diagnostics.check_routes
```

应该看到 `/api/status` 在路由列表中。

### 4. 启动服务器（重要：不要用 reload）
编辑 `run.py`，临时禁用 reload：
```python
uvicorn.run(
    "app.main:app",
    host="127.0.0.1",
    port=8000,
    reload=False  # 改为 False
)
```

然后运行：
```bash
python run.py
```

### 5. 测试
访问: http://127.0.0.1:8000/api/status

应该返回：
```json
{
  "using_real_api": true,
  "square_configured": true,
  "message": "Using real Square API",
  "environment": "production"
}
```

## 如果还是不行

检查 `app/main.py` 文件，确保第 159 行有：
```python
@app.get("/api/status")
```

如果文件正确但服务器还是旧代码，可能是：
1. Python 模块缓存问题
2. uvicorn reload 没有正确工作
3. 有多个 Python 环境

尝试：
```bash
# 使用绝对路径启动
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-reload
```

