from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import random
import os
import json
import glob
from datetime import datetime
import uvicorn

# 云端路径常量
CONFIG_PATH_MAIN = "/root/.openclaw/openclaw.json"
CONFIG_PATH_PLUGIN = "/root/.openclaw/extensions/kimi-claw/openclaw.plugin.json"
LOG_DIR = "/root/.openclaw/"

def get_real_config():
    """
    尝试读取云端配置文件，如果不存在则返回默认模拟数据
    """
    paths = [CONFIG_PATH_MAIN, CONFIG_PATH_PLUGIN]
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"读取配置文件 {path} 失败: {e}")
    
    # 默认模拟数据
    return {
        "auto_reply": True,
        "max_tasks": 5,
        "interval_seconds": 30,
        "mode": "mock"
    }

def find_latest_log_file():
    """
    寻找 /root/.openclaw/ 下最新的 .log 文件
    """
    log_pattern = os.path.join(LOG_DIR, "*.log")
    log_files = glob.glob(log_pattern)
    if not log_files:
        return None
    # 按修改时间排序，取最新的
    return max(log_files, key=os.path.getmtime)

# 初始化 FastAPI 应用
app = FastAPI(title="Kimi Claw 监控仪表盘 API")

# 配置 CORS 中间件
# 允许所有来源，以确保本地 HTML 文件能正常访问接口
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/status")
async def get_status():
    """
    检查服务运行状态
    """
    return {"status": "ok"}

@app.get("/api/config")
async def get_config():
    """
    获取配置信息（优先读取真实文件）
    """
    return get_real_config()

@app.websocket("/ws/logs")
async def websocket_endpoint(websocket: WebSocket):
    """
    实时日志推送接口 (WebSocket)
    """
    await websocket.accept()
    
    log_file = find_latest_log_file()
    
    if log_file and os.path.exists(log_file):
        await websocket.send_json({"time": "-", "level": "INFO", "msg": f"检测到真实日志文件: {log_file}，正在实时同步..."})
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                # 首次连接：读取最后 10 行
                lines = f.readlines()
                last_lines = lines[-10:] if len(lines) > 10 else lines
                for line in last_lines:
                    if line.strip():
                        await websocket.send_json({"time": "-", "level": "INFO", "msg": line.strip()})
                
                # 移动到文件末尾
                f.seek(0, os.SEEK_END)
                
                while True:
                    line = f.readline()
                    if not line:
                        await asyncio.sleep(1) # 等待新内容
                        continue
                        
                    # 简单的格式化，如果是标准 Kimi Claw 日志可以更精细地解析
                    await websocket.send_json({
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "level": "INFO",
                        "msg": line.strip()
                    })
        except WebSocketDisconnect:
            print("WebSocket client disconnected")
        except Exception as e:
            print(f"Log reading error: {e}")
            await websocket.send_json({"time": "-", "level": "WARNING", "msg": f"读取日志出错: {e}"})
    else:
        # 回退模式：模拟日志
        await websocket.send_json({"time": "-", "level": "WARNING", "msg": "未找到云端日志文件，进入模拟演示模式。"})
        log_messages = [
            "正在扫描新消息...",
            "发现待处理任务 ID: #1024",
            "任务解析完成，准备回复",
            "成功发送回复消息",
            "检测到网络波动，重试中...",
            "跳过重复消息",
            "正在同步数据到本地...",
            "配置已更新",
            "Kimi 正在思考中..."
        ]
        levels = ["INFO", "SUCCESS", "WARNING"]
        try:
            while True:
                now = datetime.now().strftime("%H:%M:%S")
                level = random.choice(levels)
                msg = random.choice(log_messages)
                await websocket.send_json({"time": now, "level": level, "msg": msg})
                await asyncio.sleep(2)
        except WebSocketDisconnect:
            print("WebSocket client disconnected")

if __name__ == "__main__":
    # 配置并启动服务
    # 监听 0.0.0.0 以允许外部访问，端口号设为 8000
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
