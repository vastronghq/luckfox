import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from periphery import PWM

# --- 硬件校准区 ---
SERVO_FREQ = 50

# 建议先测试这两个值。如果舵机发出“嗡嗡”声说明到头了，请立刻调大 MIN 或调小 MAX
DUTY_MIN = 0.025  # 对应 0.5ms (理论 0度)
DUTY_MAX = 0.125  # 对应 2.5ms (理论 180度)
DUTY_V_MAX_LIMIT = 0.025 + (130 / 180) * (0.125 - 0.025)  # ≈ 0.0972

current_duty = (DUTY_MIN + DUTY_MAX) / 2
current_duty_v = (DUTY_MIN + DUTY_MAX) / 2


def init_pwm():
    try:
        pwm = PWM(10, 0)
        pwm_v = PWM(9, 0)
        pwm.frequency = SERVO_FREQ
        pwm_v.frequency = SERVO_FREQ
        pwm.duty_cycle = current_duty
        pwm_v.duty_cycle = 0.025 + (30 / 180) * (0.125 - 0.025)
        pwm.enable()
        pwm_v.enable()
        print(f"PWM 已就绪: 范围 {DUTY_MIN} - {DUTY_MAX}")
        return pwm, pwm_v
    except Exception as e:
        print(f"初始化失败: {e}")
        return None


pwm, pwm_v = init_pwm()


class ServoHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        global current_duty
        global current_duty_v
        path = self.path.strip("/")

        # 目标位置设定，0.004 的增量大约对应 7.2 度，可以根据实际需要微调
        if path == "reset":
            target_duty_h = (DUTY_MIN + DUTY_MAX) / 2
            target_duty_v = (DUTY_MIN + DUTY_MAX) / 2
            current_duty = self.smooth_move(pwm, current_duty, target_duty_h)
            current_duty_v = self.smooth_move(pwm_v, current_duty_v, target_duty_v)
            current_postion = 90.0  # 复位后的中间度数
        elif path == "right":
            target_duty = max(DUTY_MIN, current_duty - 0.004)
            current_duty = self.smooth_move(pwm, current_duty, target_duty)
            current_postion = self.calc_angle(current_duty)
        elif path == "left":
            target_duty = min(DUTY_MAX, current_duty + 0.004)
            current_duty = self.smooth_move(pwm, current_duty, target_duty)
            current_postion = self.calc_angle(current_duty)
        elif path == "up":
            target_duty = max(DUTY_MIN, current_duty_v - 0.004)
            current_duty_v = self.smooth_move(pwm_v, current_duty_v, target_duty)
            current_postion = self.calc_angle(current_duty_v)
        elif path == "down":
            target_duty = min(DUTY_V_MAX_LIMIT, current_duty_v + 0.004)
            current_duty_v = self.smooth_move(pwm_v, current_duty_v, target_duty)
            current_postion = self.calc_angle(current_duty_v)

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

    def smooth_move(self, target_pwm, start_duty, target_duty):
        sub_steps = 10
        step_delay = 0.01
        increment = (target_duty - start_duty) / sub_steps

        temp_duty = start_duty
        for _ in range(sub_steps):
            temp_duty += increment
            target_pwm.duty_cycle = round(temp_duty, 4)
            time.sleep(step_delay)

        return temp_duty

    # 辅助函数：计算角度
    def calc_angle(self, duty):
        return (duty - DUTY_MIN) / (DUTY_MAX - DUTY_MIN) * 180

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
