import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from periphery import PWM

# --- 硬件校准区 ---
SERVO_FREQ = 50

# 建议先测试这两个值。如果舵机发出“嗡嗡”声说明到头了，请立刻调大 MIN 或调小 MAX
DUTY_MIN = 0.025  # 对应 0.5ms (理论 0度)
DUTY_MAX = 0.125  # 对应 2.5ms (理论 180度)
# 垂直限制：0度到 130度
DUTY_V_MAX_LIMIT = 0.025 + (120 / 180) * (0.125 - 0.025)  # ≈ 0.0972

# --- 全局状态变量 (持久化存储位置) ---
INIT_DUTY_H = DUTY_MIN + (90 / 180) * (DUTY_MAX - DUTY_MIN)
INIT_DUTY_V = DUTY_MIN + (30 / 180) * (DUTY_MAX - DUTY_MIN)

current_duty_h = INIT_DUTY_H
current_duty_v = INIT_DUTY_V


def init_pwm():
    # 强制激活内核节点 (解决依赖 led.py 的问题)
    # for chip in [9, 10]:
    #     if not os.path.exists(f"/sys/class/pwm/pwmchip{chip}/pwm0"):
    #         try:
    #             with open(f"/sys/class/pwm/pwmchip{chip}/export", "w") as f:
    #                 f.write("0")
    #             time.sleep(0.5)
    #         except:
    #             pass
    try:
        pwm_h = PWM(10, 0)
        pwm_v = PWM(9, 0)
        pwm_h.frequency = SERVO_FREQ
        pwm_v.frequency = SERVO_FREQ

        # 初始位置
        pwm_h.duty_cycle = round(current_duty_h, 4)
        pwm_v.duty_cycle = round(current_duty_v, 4)

        pwm_h.enable()
        pwm_v.enable()
        print("PWM 初始化完成: (H)PWM10-M1, (V)PWM9-M1")
        return pwm_h, pwm_v
    except Exception as e:
        print(f"PWM 初始化失败: {e}")
        return None, None


pwm_h, pwm_v = init_pwm()


class ServoHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        # 声明全局变量，确保能“记住”上次的位置
        global current_duty_h, current_duty_v
        path = self.path.strip("/")
        step = 0.004  # 步进值，0.004 的增量大约对应 7.2 度，可以根据实际需要微调

        if path == "reset":
            # sub_steps不宜设置的过大，以免超时
            current_duty_h = self.smooth_move(
                pwm_h,
                current_duty_h,
                INIT_DUTY_H,
                sub_steps=64,
            )

            current_duty_v = self.smooth_move(
                pwm_v,
                current_duty_v,
                INIT_DUTY_V,
                sub_steps=64,
            )
            print("双轴同步复位完成")
        elif path == "right":
            target = max(DUTY_MIN, current_duty_h - step)
            current_duty_h = self.smooth_move(pwm_h, current_duty_h, target)
        elif path == "left":
            target = min(DUTY_MAX, current_duty_h + step)
            current_duty_h = self.smooth_move(pwm_h, current_duty_h, target)
        elif path == "up":
            target = max(DUTY_MIN, current_duty_v - step)
            current_duty_v = self.smooth_move(pwm_v, current_duty_v, target)
        elif path == "down":
            target = min(DUTY_V_MAX_LIMIT, current_duty_v + step)
            current_duty_v = self.smooth_move(pwm_v, current_duty_v, target)

        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        response = {
            "status": "ok",
            "instruction": path,
            "h_pos": f"{self.calc_angle(current_duty_h):.1f}°",
            "v_pos": f"{self.calc_angle(current_duty_v):.1f}°",
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def smooth_move(
        self, target_pwm, start_duty, target_duty, sub_steps=8, step_delay=0.01
    ):
        increment = (target_duty - start_duty) / sub_steps

        temp_duty = start_duty
        for _ in range(sub_steps):
            temp_duty += increment
            target_pwm.duty_cycle = round(temp_duty, 4)
            time.sleep(step_delay)

        return temp_duty

    # 计算角度
    def calc_angle(self, duty):
        return (duty - DUTY_MIN) / (DUTY_MAX - DUTY_MIN) * 180

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    if not pwm_h or not pwm_v:
        print("无法启动服务器，硬件初始化失败")
        exit(1)

    server = HTTPServer(("0.0.0.0", 8080), ServoHandler)
    print("Luckfox 舵机双轴控制服务已启动 (Port 8080)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # Ctrl+C
        print("\n正在关闭...")
    finally:
        server.server_close()
        print("服务器已关闭")
        pwm_h.close()
        pwm_v.close()
        print("PWM 已关闭")
