import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from periphery import PWM

# --- 硬件校准区 ---
SERVO_FREQ = 50

# 建议先测试这两个值。如果舵机发出“嗡嗡”声说明到头了，请立刻调大 MIN 或调小 MAX
DUTY_MIN = 0.025  # 对应 0.5ms (理论 0度)
DUTY_MAX = 0.125  # 对应 2.5ms (理论 180度)

current_duty = (DUTY_MIN + DUTY_MAX) / 2


def init_pwm():
    try:
        pwm = PWM(10, 0)
        pwm.frequency = SERVO_FREQ
        pwm.duty_cycle = current_duty
        pwm.enable()
        print(f"PWM 已就绪: 范围 {DUTY_MIN} - {DUTY_MAX}")
        return pwm
    except Exception as e:
        print(f"初始化失败: {e}")
        return None


pwm = init_pwm()


class ServoHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        global current_duty
        path = self.path.strip("/")

        # 目标位置设定，0.004 的增量大约对应 7.2 度，可以根据实际需要微调
        if path == "reset":
            target_duty = (DUTY_MIN + DUTY_MAX) / 2
        elif path == "right":
            target_duty = min(DUTY_MAX, current_duty + 0.004)
        elif path == "left":
            target_duty = max(DUTY_MIN, current_duty - 0.004)
        else:
            target_duty = current_duty

        # 使用平滑滑动逻辑移动到 target_duty
        sub_steps = 15  # 复位时可以步数多一点，更丝滑
        step_delay = 0.01
        increment = (target_duty - current_duty) / sub_steps

        for _ in range(sub_steps):
            current_duty += increment
            pwm.duty_cycle = round(current_duty, 4)
            time.sleep(step_delay)

        current_postion = (current_duty - DUTY_MIN) / (DUTY_MAX - DUTY_MIN) * 180
        print(f"指令: {path} | 当前位置: {current_postion:.1f}°")

        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        response = {
            "status": "ok",
            "direction": path,
            "position": f"{current_postion:.1f}°",
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8080), ServoHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass  # Ctrl+C
    finally:
        server.server_close()
        print("服务器已关闭")
        pwm.close()
        print("PWM 已关闭")
