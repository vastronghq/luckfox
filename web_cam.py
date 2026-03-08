import os
import subprocess
import threading
import time
from datetime import datetime

import cv2
import requests
from flask import Flask, Response, jsonify, render_template, send_from_directory

app = Flask(
    __name__,
    static_folder="./web_cam_react/dist/assets",
    template_folder="./web_cam_react/dist",
)

# 定义板子的推流地址
RTSP_URL = "rtsp://192.168.10.193/live/0"

# 定义板子的控制地址
LUCKFOX_IP = "192.168.10.193"
SERVO_URL = f"http://{LUCKFOX_IP}:8080"

# --- 录像控制变量 ---
is_recording = False
video_writer = None
record_thread = None
save_path = "recordings"

RECORD_FOLDER = os.path.join(os.getcwd(), save_path)

# def record_logic():
#     global is_recording, video_writer
#     # 重新建立一个抓流器用于录像，避免干扰预览流
#     # OpenCV 默认可能使用 UDP 传输 RTSP，UDP 容易丢包。强制使用 TCP 会稳定很多。
#     os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
#     cap_rec = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

#     # 获取码流参数
#     width = int(cap_rec.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap_rec.get(cv2.CAP_PROP_FRAME_HEIGHT))
#     fps = 20.0  # 建议根据实际情况微调

#     # 确保保存目录存在
#     if not os.path.exists(save_path):
#         os.makedirs(save_path)

#     filename = os.path.join(save_path, f"rec_{int(time.time())}.mp4")
#     fourcc = cv2.VideoWriter_fourcc(*"avc1")
#     video_writer = cv2.VideoWriter(filename, fourcc, fps, (width, height))

#     while is_recording:
#         success, frame = cap_rec.read()
#         if success:
#             video_writer.write(frame)
#         else:
#             break

#     video_writer.release()
#     cap_rec.release()
#     print(f"录像已保存: {filename}")


# 录像逻辑
# 改用 ffmpeg 库来保存录像，以减少存储占用
# conda install ffmpeg -c conda-forge 安装不上
# 手动下载ffmpeg（https://www.google.com/search?q=https://www.gyan.dev/ffmpeg/builds/ffmpeg-git-full.7z）
def record_logic():
    global is_recording
    # 确保保存目录存在
    if not os.path.exists(save_path):
        os.makedirs(save_path)

    now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(save_path, f"rec_{now}.mp4")

    # 这里的参数是关键：
    # -crf 23: 恒定质量因子。数字越大质量越低，范围 0-51。23 是平衡点。
    # -preset veryfast: 压缩速度。
    cmd = [
        ".\\ffmpeg-8.0.1-full_build\\bin\\ffmpeg.exe",
        "-y",
        "-rtsp_transport",
        "tcp",
        "-i",
        RTSP_URL,
        # 视频处理
        "-c:v",
        "libx264",
        "-crf",
        "25",  # 调大这个数字可以显著减小体积
        "-preset",
        "veryfast",
        # "-c",
        # "copy",  # 摄像头已经是 H.264/H.265 格式了，直接复制，不编码
        # 分辨率调整（可选 - 如果不需要5MP）
        "-vf",
        "scale=1280:-1",  # 降级到720p，根据高度自动计算宽度，保持比例，牺牲画质，可以减小7倍体积
        # 帧率控制（可选）
        # "-r", "15",  # 降到15fps，进一步减小
        "-movflags",
        "faststart",  # 关键点1：即使损坏也能增加修复机率，且让网页播放更快
        # 音频处理
        "-an",  # 禁用音频（监控通常不需要）
        filename,
    ]

    # 使用 ffmpeg 录制，体积至少缩小 4-5 倍
    # 关键点2：必须加上 stdin=subprocess.PIPE，这样我们才能给它发命令
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        # stdout=subprocess.PIPE,
        # stderr=subprocess.PIPE,
        # creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )

    print(f"开始录制: {filename}")

    while is_recording:
        time.sleep(1)

    # 关键点3：优雅退出。向 FFmpeg 发送一个 'q' 字符，告诉它“录制结束，请写好索引再走”
    try:
        process.communicate(input=b"q", timeout=5)
    except subprocess.TimeoutExpired:
        # 如果 5 秒内没停，再强行结束
        process.kill()
        print("FFmpeg 响应超时，已强制结束")


# --- 获取录像文件列表接口 ---
@app.route("/api/list_recordings")
def list_recordings():
    if not os.path.exists(RECORD_FOLDER):
        return jsonify([])
    # 获取目录下所有 .avi 文件并按时间排序
    files = [f for f in os.listdir(RECORD_FOLDER) if f.endswith(".mp4")]
    files.sort(
        key=lambda x: os.path.getmtime(os.path.join(RECORD_FOLDER, x)), reverse=True
    )
    return jsonify(files)


# --- 播放接口 --- (支持断点续传，对倍速和进度条拖动非常重要)
@app.route("/api/play/<filename>")
def play_video(filename):
    # send_from_directory 会自动处理浏览器的 Range 请求（即拖动进度条）
    return send_from_directory("recordings", filename)


# 视频流生成器，持续从 RTSP 抓取帧并转码为 JPEG 格式发送给前端
def get_frame():
    # 建立连接
    cap = cv2.VideoCapture(RTSP_URL)
    while True:
        success, frame = cap.read()
        if not success:
            break
        # 转码为 JPG
        ret, buffer = cv2.imencode(".jpg", frame)
        frame_bytes = buffer.tobytes()
        # 按照网页视频流格式发送
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")


# --- 视频流接口 ---
@app.route("/video")
def video():
    return Response(get_frame(), mimetype="multipart/x-mixed-replace; boundary=frame")


# --- 录像接口 ---
@app.route("/api/record/<action>", methods=["POST"])
def record_control(action):
    global is_recording, record_thread
    if action == "start":
        if not is_recording:
            is_recording = True
            record_thread = threading.Thread(target=record_logic)
            record_thread.start()
            return jsonify({"status": "recording"})
    elif action == "stop":
        is_recording = False
        if record_thread:
            record_thread.join()
        return jsonify({"status": "stopped"})
    return jsonify({"status": "error"})


# --- 舵机控制接口 ---
@app.route(
    "/api/servo/<action>", methods=["POST"]
)  # 确保与前端 StreamViewer.jsx 调用的方法一致
def handle_servo(action):
    try:
        # 转发请求到 Luckfox Pico
        # action 内容为 "left", "right", "up", "down", 或 "reset"
        response = requests.post(f"{SERVO_URL}/{action}", timeout=2)
        return jsonify(response.json())
    except Exception as e:
        print(f"转发控制指令失败: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# --- 首页 ---：显示视频流和控制按钮
@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    # 运行在电脑的 5000 端口
    app.run(host="0.0.0.0", port=5000, debug=False)
