# Luckfox Pico + MIS5001 网页拉流架构

Luckfox Pico RTSP → 后端 (Flask) → 前端（React）

# Luckfox Pico 云台网页端局域网控制架构

前端（React） → 后端 (Flask) → Luckfox Pico → 舵机

1. 前端 (React + tailwindcss + shadcn @ localhost:5173)
   角色：交互发起者。
   动作：用户点击按钮触发 fetch 请求，将控制意图（如 left 或 right）POST至同域代理接口。
   注：在vite.config.js中配置代理，前端 fetch 时应使用相对路径（如 /api/servo/left），由 Vite 代理识别前缀并转发给 Flask。这能避免代码中硬编码 localhost:5000 导致的部署问题。

2. 后端 (Flask @ localhost:5000)
   角色： 中转层，网关代理 (Proxy)。
   动作：接收前端的 POST 请求。由于浏览器无法直接稳定控制局域网内的嵌入式设备，Flask 负责将指令二次转发（使用 requests 库）至 Luckfox Pico 的静态 IP 端口。

3. Luckfox Pico (Python @ 192.168.10.193:8080)
   角色：硬件执行器。
   动作：开启一个http服务，监听 8080 端口，接收来自 Flask 的 HTTP 指令，并将其映射为 Linux 底层的 PWM 信号，最终驱动舵机转动。
   注：
   1. 为了简便，舵机直接由板子供电：VBUS供电，PWM10_M1信号，GND共地。根据官方文档启用PWM10_M1的PWM信号控制：https://wiki.luckfox.com/zh/Luckfox-Pico-Pro-Max/PWM
   2. servo_server_luckfox.py(http服务)需上传至luckfox pico运行
   3. servo_server_luckfox.py的后台运行：nohup python -u servo_server_luckfox.py &
   4. servo_server_luckfox.py的开机自启：https://wiki.luckfox.com/zh/Luckfox-Pico-Pro-Max/Autostart
      1. 在开发板上创建开机自启脚本：`vi /etc/init.d/S99servo`，内容如下。注：不建议在windows上编写和上传，否则可能因含有windows的换行符而无法启动
      2. 加权：`chmod +x /etc/init.d/S99servo`
      3. （optional）手动启动：`/etc/init.d/S99servo start`

      ```shell
      #!/bin/sh

      case "$1" in
        start)
          echo "Starting Servo Server..."
          # 等待系统完全稳定
          sleep 10
          nohup /usr/bin/python3 -u /root/servo_server_luckfox.py > /root/servo_server.log 2>&1 &
          ;;
        stop)
          echo "Stopping Servo Server..."
          # 找到进程并杀死
          killall python3
          ;;
        restart)
          $0 stop
          $0 start
          ;;
        *)
          echo "Usage: $0 {start|stop|restart}"
          exit 1
      esac

      exit 0
      ```

## Quick Start

### 第一步：准备 Luckfox Pico

1. 将 `servo_server_luckfox.py` 上传至板子。
2. 运行服务：`python3 servo_server_luckfox.py`。
3. 确保板子与 PC 处于同一局域网。

### 第二步：编译前端

1. 在 `web_cam_react` 目录下运行 `npm install`。
2. 运行 `npm run build` 编译生成静态文件。

### 第三步：启动后端网关 (PC)

1. 启动 Flask：`uv run web_cam.py`。(未安装`uv`则用`python web_cam.py`启动)
2. 访问 `http://localhost:5000` 即可进入监控控制台。
