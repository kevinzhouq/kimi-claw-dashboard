#!/bin/bash

# Kimi Claw Dashboard 部署打包脚本
# 该脚本将 backend/, frontend/ 和 requirements.txt 打包为 tar.gz 文件

OUTPUT_FILE="kimi-claw-dashboard.tar.gz"

echo "正在准备打包 Kimi Claw Dashboard..."

# 检查必要文件/文件夹是否存在
if [ ! -d "backend" ] || [ ! -d "frontend" ] || [ ! -f "requirements.txt" ]; then
    echo "错误：未找到 backend/, frontend/ 或 requirements.txt"
    exit 1
fi

# 执行打包
# --exclude 可以排除一些不需要的文件，如 __pycache__
tar -czvf $OUTPUT_FILE \
    backend/ \
    frontend/ \
    requirements.txt \
    --exclude="__pycache__" \
    --exclude="*.pyc"

if [ $? -eq 0 ]; then
    echo "------------------------------------------------"
    echo "打包成功！"
    echo "生成文件: $OUTPUT_FILE"
    echo "你可以将此文件上传到服务器并解压："
    echo "  tar -xzvf $OUTPUT_FILE"
    echo "然后在服务器运行: uv run python backend/main.py"
    echo "------------------------------------------------"
else
    echo "打包失败，请检查 tar 命令是否可用或权限是否足够。"
    exit 1
fi
