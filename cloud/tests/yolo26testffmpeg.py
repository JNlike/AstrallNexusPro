from ultralytics import YOLO
import cv2
import subprocess

# ===================== 【必改配置】 =====================
# 1. 摄像头RTSP地址
RTSP_URL = "rtsp://127.0.0.1:554/live/dog_camera"
# 2. YOLO26模型路径（Windows路径加r，修复转义警告）
MODEL_PATH = r"D:\Code\PyProject\AstrallNexusPro\cloud\models\yolo26n.pt"
# 3. ZLMediaKit推流地址（RTMP协议，标准格式）
ZLMEIDIAKIT_RTMP = "rtmp://127.0.0.1:1935/live/yolo26_detect"
# 4. 仅检测人（类别0）
DETECT_CLASS = [0]
# ======================================================

# 加载YOLO26模型
model = YOLO(MODEL_PATH)

# 打开RTSP视频流
cap = cv2.VideoCapture(RTSP_URL)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 降低延迟

# 获取视频流参数（分辨率、帧率）
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = int(cap.get(cv2.CAP_PROP_FPS)) or 25  # 自动获取帧率，默认25

if not cap.isOpened():
    print("❌ RTSP流连接失败")
    exit()

# ===================== FFmpeg 推流命令 =====================
# 核心：管道接收OpenCV帧 → H264编码 → 推流到ZLMediaKit
ffmpeg_cmd = [
    'ffmpeg',
    '-y',  # 覆盖输出文件
    '-f', 'rawvideo',  # 输入格式：原始视频帧
    '-vcodec', 'rawvideo',
    '-pix_fmt', 'bgr24',  # OpenCV默认像素格式
    '-s', f'{width}x{height}',  # 分辨率
    '-r', str(fps),  # 帧率
    '-i', '-',  # 从标准输入读取帧数据
    '-c:v', 'libx264',  # H.264硬编码
    '-preset', 'ultrafast',  # 极速编码（降低推流延迟）
    '-tune', 'zerolatency',  # 零延迟模式
    '-f', 'flv',  # 输出FLV格式推流
    ZLMEIDIAKIT_RTMP  # ZLMediaKit推流地址
]

# 启动FFmpeg子进程（管道通信）
ffmpeg_process = subprocess.Popen(
    ffmpeg_cmd,
    stdin=subprocess.PIPE,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

print("✅ 启动成功！")
print(f"📺 推流地址：{ZLMEIDIAKIT_RTMP}")
print(f"🎬 ZLMediaKit播放地址：rtsp://127.0.0.1:554/rtmp{ZLMEIDIAKIT_RTMP.split('live')[-1]}")
print("按 Q 键退出\n")

# ===================== 主循环：检测+推流 =====================
while True:
    ret, frame = cap.read()
    if not ret:
        print("🔌 视频流断开")
        break

    # YOLO26检测（关闭stream=True，彻底修复generator报错）
    results = model(frame, classes=DETECT_CLASS, conf=0.25)
    # 绘制检测框
    annotated_frame = results[0].plot()

    # 1. 本地窗口显示
    cv2.imshow("YOLO26 检测 + ZLMediaKit推流", annotated_frame)

    # 2. 帧数据写入FFmpeg管道，推流到ZLMediaKit
    ffmpeg_process.stdin.write(annotated_frame.tobytes())

    # 按Q退出
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# ===================== 释放资源 =====================
cap.release()
ffmpeg_process.stdin.close()
ffmpeg_process.wait()
cv2.destroyAllWindows()