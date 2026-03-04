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

        # --- 平滑控制逻辑 ---
        # 目标跨度：每次请求总共移动的距离
        total_move = 0.008
        # 分成多少步完成：步数越多越平滑，但延迟会增加
        sub_steps = 10
        # 每步的间隔：单位秒
        step_delay = 0.01

        increment = total_move / sub_steps

        if path == "right":
            for _ in range(sub_steps):
                new_duty = current_duty + increment
                if new_duty <= DUTY_MAX:
                    current_duty = new_duty
                    pwm.duty_cycle = round(current_duty, 4)
                    time.sleep(step_delay)
                else:
                    break
        elif path == "left":
            for _ in range(sub_steps):
                new_duty = current_duty - increment
                if new_duty >= DUTY_MIN:
                    current_duty = new_duty
                    pwm.duty_cycle = round(current_duty, 4)
                    time.sleep(step_delay)
                else:
                    break

        print(
            f"当前位置: {((current_duty - DUTY_MIN) / (DUTY_MAX - DUTY_MIN) * 180):.1f}° (左 180° ← 90° → 0° 右)"
        )

        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status": "ok"}')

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
