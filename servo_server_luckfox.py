from http.server import BaseHTTPRequestHandler, HTTPServer

from periphery import PWM

# --- PWM 初始化 ---
PERIOD = 20000000
DUTY_MIN = 500000  # 0度
DUTY_MAX = 2500000  # 180度
current_duty = (DUTY_MIN + DUTY_MAX) // 2  # 初始中间位置

pwm = PWM(10, 0)
pwm.period_ns = PERIOD
pwm.duty_cycle_ns = current_duty
pwm.enabled = True


class ServoHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        global current_duty
        # 解析路径，例如 /left 或 /right
        path = self.path.strip("/")
        step = 100000  # 步进值，约 9 度

        if path == "left":
            current_duty = max(DUTY_MIN, current_duty + step)
            print(f"向左移动, 当前占空比: {current_duty}")
        elif path == "right":
            current_duty = min(DUTY_MAX, current_duty - step)
            print(f"向右移动, 当前占空比: {current_duty}")

        pwm.duty_cycle_ns = current_duty

        # 返回响应
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status": "ok"}')


if __name__ == "__main__":
    # 监听板子自己的 8080 端口
    server = HTTPServer(("0.0.0.0", 8080), ServoHandler)
    print("Luckfox 舵机控制服务已启动 (Port 8080)...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pwm.enabled = False
        pwm.close()
