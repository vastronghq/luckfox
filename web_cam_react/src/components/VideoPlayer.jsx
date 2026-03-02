/*
 * Copyright (c) 2026 by hqwang, All Rights Reserved.
 *
 * @Software     : VScode
 * @Author       : hqwang
 * @Date         : 2026-03-02 13:13:19
 * @LastEditTime : 2026-03-02 13:52:13
 * @Description  :
 */
import React, { useRef, useEffect } from "react";
import Plyr from "plyr";
import "plyr/dist/plyr.css";

const VideoPlayer = ({
  src,
  type = "video/mp4",
  options = {},
  onReady,
  onPlay,
  onPause,
  onEnded,
}) => {
  const videoRef = useRef(null);
  const playerRef = useRef(null);

  // 1. 回调函数引用（解决闭包陷阱）
  const callbacks = useRef({ onReady, onPlay, onPause, onEnded });
  useEffect(() => {
    callbacks.current = { onReady, onPlay, onPause, onEnded };
  });

  // 2. 锁定初始配置（解决 options 警告）
  // 我们只在第一次挂载时读取 options，之后 options 变动不触发重建
  const initialOptions = useRef(options);

  useEffect(() => {
    if (!videoRef.current) return;

    // 内部默认配置
    const defaultOptions = {
      controls: [
        "play-large",
        "restart",
        "rewind",
        "play",
        "fast-forward",
        "progress",
        "current-time",
        "duration",
        "mute",
        "volume",
        "settings",
        "fullscreen",
      ],
      i18n: {
        restart: "重新播放",
        rewind: "快退 {seektime}秒",
        play: "播放",
        pause: "暂停",
        fastForward: "快进 {seektime}秒",
        speed: "播放速度",
        normal: "正常",
      },
      speed: { selected: 1, options: [0.5, 0.75, 1, 1.25, 1.5, 1.75, 2] },
      // 这里用 src 初始化 storage key 没问题，因为这是初始挂载
      storage: { enabled: true, key: "plyr-" + src.split("/").pop() },
    };

    // 使用 initialOptions.current 替代 options
    const mergedOptions = { ...defaultOptions, ...initialOptions.current };

    const player = new Plyr(videoRef.current, mergedOptions);
    playerRef.current = player;

    // 事件绑定使用回调快照
    player.on("ready", (e) => callbacks.current.onReady?.(e));
    player.on("play", (e) => callbacks.current.onPlay?.(e));
    player.on("pause", (e) => callbacks.current.onPause?.(e));
    player.on("ended", (e) => callbacks.current.onEnded?.(e));

    return () => {
      if (playerRef.current) {
        playerRef.current.destroy();
        playerRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // 此时 [] 是安全的，因为引用的都是 Ref 或内部变量

  // 3. 核心：通过 Plyr API 切换视频源，不销毁实例
  useEffect(() => {
    if (playerRef.current && src) {
      playerRef.current.source = {
        type: "video",
        sources: [{ src, type }],
      };
    }
  }, [src, type]);

  return (
    <div className="video-player-container">
      <video ref={videoRef} className="plyr-react" playsInline />
    </div>
  );
};

export default VideoPlayer;
