/*
 * Copyright (c) 2026 by hqwang, All Rights Reserved.
 *
 * @Software     : VScode
 * @Author       : hqwang
 * @Date         : 2026-03-01 15:36:39
 * @LastEditTime : 2026-03-06 22:44:28
 * @Description  :
 */
import { useState, useRef } from "react";
import { Fragment } from "react";
import { Button } from "./ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import {
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  ChevronDown,
  RotateCcw,
} from "lucide-react";
import VideoPlayer from "./VideoPlayer";

export default function StreamViewer() {
  // --- 录像状态管理 ---
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [recordList, setRecordList] = useState([]);
  const [showGallery, setShowGallery] = useState(false);
  const [selectedVideo, setSelectedVideo] = useState(null);
  const [zoom, setZoom] = useState(1);
  const timerRef = useRef(null);
  const intervalRef = useRef(null); // 用于记录定时器
  // 建议定义一个按钮列表，让代码更整洁
  const controls = [
    "抓拍",
    "云台左",
    "云台右",
    "开灯",
    "关灯",
    "预设点",
    "设置",
  ];

  // 格式化计时 00:00
  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60)
      .toString()
      .padStart(2, "0");
    const s = (seconds % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
  };

  // 录像切换逻辑
  const toggleRecord = async () => {
    const action = isRecording ? "stop" : "start";
    try {
      const res = await fetch(`/api/record/${action}`, { method: "POST" });
      const data = await res.json();
      console.log("录像状态切换响应:", data);

      if (data.status === "recording") {
        setIsRecording(true);
        setRecordingTime(0);
        timerRef.current = setInterval(() => {
          setRecordingTime((prev) => prev + 1);
        }, 1000);
      } else {
        setIsRecording(false);
        clearInterval(timerRef.current);
      }
    } catch (err) {
      console.error("请求失败", err);
    }
  };

  // 获取文件列表
  const fetchRecords = async () => {
    try {
      const res = await fetch("/api/list_recordings");
      const data = await res.json();
      setRecordList(data);
      setShowGallery(true);
    } catch (err) {
      console.error("无法获取列表", err);
    }
  };

  // 播放器配置
  const playerOptions = {
    autoplay: false,
    muted: false,
    loop: {
      active: false,
    },
    // 隐藏某些控件
    // controls: ['play-large', 'play', 'progress', 'current-time', 'mute', 'volume', 'fullscreen']
  };

  const handlePlay = () => {
    console.log("视频开始播放");
    // 可以在这里做埋点统计
  };

  const handleTimeUpdate = (currentTime) => {
    console.log("当前播放时间：", currentTime);
    // 可以在这里保存播放进度
  };

  const handleServoControl = async (action) => {
    try {
      const res = await fetch(`/api/servo/${action}`, {
        method: "POST", // 明确语义：这是一个指令，不是查询
      });
      const data = await res.json();
      console.log("舵机控制结果:", data);
    } catch (err) {
      console.error("控制指令发送失败:", err);
    }
  };

  // 停止转动的函数
  const stopServo = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
      console.log("停止转动");
    }
  };

  // 开始转动的函数 (长按触发)
  const startServo = (action) => {
    if (intervalRef.current) return; // 防止重复触发

    // 立即执行一次
    handleServoControl(action);

    // 设置定时器，每 150ms 发送一次请求
    intervalRef.current = setInterval(() => {
      handleServoControl(action);
    }, 150);
  };

  return (
    <div className="flex h-screen flex-col bg-slate-50">
      {/* Header - 保持简洁 */}
      <header className="z-40 w-full shrink-0 border-b bg-amber-400 p-3 text-center shadow-sm">
        <h1 className="text-xl font-bold text-slate-800">
          Luckfox 实时监控终端
        </h1>
      </header>

      {/* Main Content - 核心优化区 */}
      <main className="flex grow overflow-hidden">
        {/* 左侧视频区：flex-grow 占据剩余所有空间 */}
        <section className="flex grow items-center justify-center overflow-hidden bg-black">
          <div className="relative flex h-full w-full items-center justify-center">
            <img
              src="/video"
              alt="Live Stream"
              className="max-h-full max-w-full object-contain shadow-2xl"
            />
            {/* 状态标签层 */}
            {/* 在视频左上角加个实时标签，更有监控感 */}
            <div className="absolute top-4 left-4 flex flex-col gap-2">
              <span className="flex items-center gap-2 rounded bg-black/50 px-2 py-1 text-sm text-white">
                <span className="h-2 w-2 animate-pulse rounded-full bg-red-500"></span>
                LIVE - 192.168.10.76
              </span>
            </div>
          </div>
        </section>

        {/* 右侧控制栏：固定宽度，按钮紧凑排列 */}
        <aside className="flex w-96 flex-col overflow-y-auto border-l bg-white p-4 shadow-inner">
          <h2 className="mb-4 text-sm font-semibold tracking-wider text-slate-500 uppercase">
            控制面板
          </h2>
          <fieldset className="rounded-lg border p-4 pt-2">
            <legend className="px-2 text-xs font-semibold text-slate-500">
              云台控制
            </legend>
            <div className="flex flex-col items-center justify-center -space-x-px">
              <Button
                variant="outline"
                onMouseDown={() => startServo("up")}
                onMouseUp={stopServo}
                onMouseLeave={stopServo} // 防止鼠标移出按钮后还在转
                onTouchStart={() => startServo("up")} // 兼容手机端
                onTouchEnd={stopServo}
                className="h-12 touch-none font-bold transition-colors select-none hover:bg-amber-200"
              >
                <ChevronUp />
                Up
              </Button>
              <div className="flex items-center justify-center -space-x-px">
                <Button
                  variant="outline"
                  onMouseDown={() => startServo("left")}
                  onMouseUp={stopServo}
                  onMouseLeave={stopServo} // 防止鼠标移出按钮后还在转
                  onTouchStart={() => startServo("left")} // 兼容手机端
                  onTouchEnd={stopServo}
                  className="h-12 touch-none rounded-r-none font-bold transition-colors select-none hover:bg-amber-200"
                >
                  <ChevronLeft />
                  Left
                </Button>

                <Button
                  onClick={() => handleServoControl("reset")}
                  variant="secondary"
                  className="h-12 touch-none rounded-none font-bold transition-colors select-none hover:bg-amber-200"
                >
                  <RotateCcw />
                  Reset
                </Button>

                <Button
                  variant="outline"
                  onMouseDown={() => startServo("right")}
                  onMouseUp={stopServo}
                  onMouseLeave={stopServo}
                  onTouchStart={() => startServo("right")}
                  onTouchEnd={stopServo}
                  className="h-12 touch-none rounded-l-none font-bold transition-colors select-none hover:bg-amber-200"
                >
                  Right
                  <ChevronRight />
                </Button>
              </div>
              <Button
                variant="outline"
                onMouseDown={() => startServo("down")}
                onMouseUp={stopServo}
                onMouseLeave={stopServo} // 防止鼠标移出按钮后还在转
                onTouchStart={() => startServo("down")} // 兼容手机端
                onTouchEnd={stopServo}
                className="h-12 touch-none font-bold transition-colors select-none hover:bg-amber-200"
              >
                <ChevronDown />
                Down
              </Button>
            </div>
          </fieldset>

          <fieldset className="rounded-lg border p-4 pt-2">
            <legend className="px-2 text-xs font-semibold text-slate-500">
              录像控制
            </legend>
            <div className="grid grid-cols-2 gap-3">
              <Button
                onClick={toggleRecord}
                variant="outline"
                className={
                  isRecording
                    ? "h-12 bg-red-600 font-bold text-white transition-colors hover:bg-red-700 hover:text-white focus:ring-red-300"
                    : "h-12 font-bold transition-colors hover:border-amber-400 hover:bg-amber-50"
                }
              >
                {isRecording ? (
                  <div className="flex items-center gap-2">
                    停止录像 (
                    <span className="h-2 w-2 animate-ping rounded-full bg-white"></span>
                    {formatTime(recordingTime)})
                  </div>
                ) : (
                  "开始录像"
                )}
              </Button>
              <Button
                onClick={fetchRecords}
                variant="outline"
                className="h-12 font-bold transition-colors hover:border-amber-400 hover:bg-amber-50"
              >
                📂 历史录像回放
              </Button>
            </div>
          </fieldset>

          <fieldset className="rounded-lg border p-4 pt-2">
            <legend className="px-2 text-xs font-semibold text-slate-500">
              放大控制
            </legend>
            <div className="mx-auto flex w-full max-w-md items-center gap-4 rounded-lg bg-white p-4 shadow-sm">
              <span className="text-sm font-bold text-slate-500">1x</span>
              <Slider
                defaultValue={[1]} // 默认值
                min={1}
                max={3}
                step={0.1}
                // onValueChange={(vals) => setZoom(vals[0])}
                className="flex-1 cursor-pointer **:data-[slot=slider-range]:bg-amber-500 **:data-[slot=slider-thumb]:border-amber-500 **:data-[slot=slider-thumb]:bg-amber-500 **:data-[slot=slider-track]:bg-slate-200"
              />
              <span className="text-sm font-bold text-slate-500">3x</span>
              <button
                onClick={() => setZoom(1)}
                className="rounded bg-slate-100 px-2 py-1 text-xs hover:bg-slate-200"
              >
                重置
              </button>
            </div>
          </fieldset>

          <fieldset className="rounded-lg border p-4 pt-2">
            <legend className="px-2 text-xs font-semibold text-slate-500">
              其他
            </legend>
            <div className="grid grid-cols-2 gap-3">
              {controls.map((item, index) => (
                <Button
                  key={index}
                  variant="outline"
                  className="h-12 font-bold transition-colors hover:border-amber-400 hover:bg-amber-50"
                >
                  {item}
                </Button>
              ))}
            </div>
          </fieldset>

          {/* 下方可以放一些状态信息 */}
          <div className="mt-8 rounded-lg bg-slate-100 p-3 text-xs text-slate-600">
            <p>帧率: n FPS</p>
            <p>分辨率: n x n</p>
            <p>状态: 已连接</p>
          </div>
        </aside>

        {/* 简单的弹出层（Modal）展示列表 */}
        {showGallery && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
            <div className="flex h-[85vh] w-full flex-col rounded-xl bg-white shadow-2xl">
              {/* Header */}
              <div className="flex items-center justify-between border-b p-4">
                <h3 className="text-lg font-bold">
                  🎞️ 录像库 - 点击文件名预览
                </h3>
                <button
                  onClick={() => {
                    setShowGallery(false);
                    setSelectedVideo(null);
                  }}
                  className="text-2xl"
                >
                  ✕
                </button>
              </div>

              <div className="flex flex-1 overflow-hidden">
                {/* 左侧：列表 */}
                <div className="w-1/6 overflow-y-auto border-r bg-slate-50 p-2">
                  {recordList.map((file, idx) => (
                    <div
                      key={idx}
                      onClick={() => setSelectedVideo(file)}
                      className={`mb-2 cursor-pointer rounded-lg p-3 font-bold transition-all ${
                        selectedVideo === file
                          ? "bg-amber-400 font-bold text-slate-900"
                          : "text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      <p className="truncate text-xs">{file}</p>
                    </div>
                  ))}
                </div>

                {/* 右侧：播放器 */}
                <div className="relative flex flex-1 flex-col items-center justify-center bg-black p-4">
                  {selectedVideo ? (
                    <Fragment>
                      {/* <video
                        key={selectedVideo} // 切换视频时强制重新加载
                        controls
                        autoPlay
                        className="max-h-full max-w-full rounded shadow-lg"
                      >
                        <source
                          src={`/api/play/${selectedVideo}`}
                          type="video/mp4"
                        />
                        您的浏览器不支持视频播放。
                      </video> */}
                      <VideoPlayer
                        src={`/api/play/${selectedVideo}`}
                        options={playerOptions}
                        // poster="/xxxx.jpg" // 视频封面
                        onPlay={handlePlay}
                        onTimeUpdate={handleTimeUpdate}
                        onEnded={() => alert("播放完成！")}
                      />
                      <p className="absolute bottom-4 text-xs text-white/50">
                        当前播放: {selectedVideo}
                      </p>
                    </Fragment>
                  ) : (
                    <p className="text-slate-500 italic">
                      请在左侧选择一段录像
                    </p>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="shrink-0 bg-slate-800 p-2 text-center text-xs text-slate-400">
        <p>© 2026 Luckfox Monitoring System</p>
      </footer>
    </div>
  );
}
