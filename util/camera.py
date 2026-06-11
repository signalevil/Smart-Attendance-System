"""
摄像头工具模块 - 深度人脸识别 + 眨眼活体检测
集成 InsightFace (MTCNN+ArcFace) 和 dlib 眨眼检测
"""
import cv2
import os
import time
import math
from util import public_tools as tool
from util import io_tools as io
from service import hr_service as hr
from service.deep_face_service import DeepFaceRecognizer
from util.logger import get_logger

logger = get_logger("camera")

# ------------------------------------------------------------
# 可选依赖：dlib 用于眨眼检测
# ------------------------------------------------------------
try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    DLIB_AVAILABLE = False
    print("⚠️ dlib 未安装，眨眼活体检测将禁用。")

ESC_KEY = 27

# 全局深度识别器
_recognizer = None

def get_recognizer():
    global _recognizer
    if _recognizer is None:
        _recognizer = DeepFaceRecognizer(model_name='buffalo_l', ctx_id=0)
        _recognizer.load_features()
        print("✅ 深度人脸识别器已启动 (GPU)")
    return _recognizer

# ------------------------------------------------------------
# 眨眼检测相关（基于 dlib 68 关键点）
# ------------------------------------------------------------
def eye_aspect_ratio(eye_points):
    """计算眼睛纵横比 EAR"""
    A = math.dist(eye_points[1], eye_points[5])
    B = math.dist(eye_points[2], eye_points[4])
    C = math.dist(eye_points[0], eye_points[3])
    return (A + B) / (2.0 * C)

class BlinkDetector:
    def __init__(self, predictor_path, ear_thresh=0.2, consecutive_frames=1):
        if not DLIB_AVAILABLE:
            self.available = False
            return
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor(predictor_path)
        self.ear_thresh = ear_thresh
        self.consec_frames = consecutive_frames
        self.eye_closed_counter = 0
        self.available = True
        self.LEFT_EYE_START, self.LEFT_EYE_END = 42, 48
        self.RIGHT_EYE_START, self.RIGHT_EYE_END = 36, 42

    def detect(self, frame_gray):
        """检测是否发生一次眨眼，返回 (blinked, face_rect)"""
        if not self.available:
            return False, None
        faces = self.detector(frame_gray, 0)
        if len(faces) == 0:
            self.eye_closed_counter = 0
            return False, None
        face = faces[0]
        shape = self.predictor(frame_gray, face)
        left_eye = []
        right_eye = []
        for i in range(self.LEFT_EYE_START, self.LEFT_EYE_END):
            left_eye.append((shape.part(i).x, shape.part(i).y))
        for i in range(self.RIGHT_EYE_START, self.RIGHT_EYE_END):
            right_eye.append((shape.part(i).x, shape.part(i).y))
        left_ear = eye_aspect_ratio(left_eye)
        right_ear = eye_aspect_ratio(right_eye)
        ear = (left_ear + right_ear) / 2.0
        blinked = False
        if ear < self.ear_thresh:
            self.eye_closed_counter += 1
        else:
            if self.eye_closed_counter >= self.consec_frames:
                blinked = True
            self.eye_closed_counter = 0
        return blinked, face

# ------------------------------------------------------------
# 注册功能（自动连拍 + 深度特征注册）
# ------------------------------------------------------------
def register(code):
    """采集员工照片（3张），并使用第一张成功检测到人脸的照片注册特征"""
    logger.info(f"开始注册员工特征码: {code}")

    cameraCapture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cameraCapture.isOpened():
        print("❌ 摄像头打开失败")
        logger.error(f"员工 {code} 注册失败：无法打开摄像头")
        return

    print("摄像头启动中...")
    for _ in range(15):
        success, frame = cameraCapture.read()
        if success:
            cv2.imshow("register", frame)
            cv2.waitKey(50)

    shooting_time = 0
    saved_photos = []
    print("3秒后开始自动拍照，请对准摄像头...")
    for i in range(3, 0, -1):
        print(f"  {i}...")
        for _ in range(10):
            success, frame = cameraCapture.read()
            if success:
                display = frame.copy()
                cv2.putText(display, f"Auto capture in {i}...",
                           (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 2)
                cv2.imshow("register", display)
                cv2.waitKey(100)

    while shooting_time < 3:
        success, frame = cameraCapture.read()
        if not success:
            logger.error(f"员工 {code} 注册过程中读取画面失败")
            break
        display = frame.copy()
        cv2.putText(display, f"Photo {shooting_time + 1}/3",
                   (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 2)
        cv2.imshow("register", display)
        cv2.waitKey(1)

        img_name = f"{io.PIC_PATH}{code}{tool.randomNumber(8)}.png"
        pic_dir = os.path.dirname(os.path.abspath(img_name))
        if pic_dir:
            os.makedirs(pic_dir, exist_ok=True)
        result = cv2.imwrite(img_name, frame)
        if result and os.path.exists(img_name):
            shooting_time += 1
            saved_photos.append(frame)
            print(f"✅ 第 {shooting_time}/3 张已保存: {img_name}")
            logger.debug(f"员工 {code} 保存照片 {img_name}")
        else:
            print(f"❌ 保存失败: {img_name}")
            logger.warning(f"员工 {code} 保存照片失败: {img_name}")
        if shooting_time < 3:
            time.sleep(1.5)

    cv2.destroyAllWindows()
    cameraCapture.release()

    if saved_photos:
        recognizer = get_recognizer()
        if recognizer.register_face(code, saved_photos[0]):
            print("🎉 深度特征注册成功！")
            logger.info(f"员工 {code} 注册完成，保存 {shooting_time} 张照片，深度特征注册成功")
        else:
            print("⚠️ 未检测到人脸，特征注册失败，请重新录入")
            logger.error(f"员工 {code} 注册失败：未从照片中检测到人脸")
    else:
        print("\n⚠️ 未保存任何照片，请检查路径权限")
        logger.error(f"员工 {code} 注册失败：未保存任何照片")

# ------------------------------------------------------------
# 打卡功能（深度识别 + 眨眼活体检测 + 实时画框）
# ------------------------------------------------------------
def clock_in():
    logger.info("开启打卡摄像头")

    recognizer = get_recognizer()

    # 初始化眨眼检测器（如果可用）
    blink_detector = None
    if DLIB_AVAILABLE:
        predictor_path = os.path.join(os.getcwd(), "cascades", "shape_predictor_68_face_landmarks.dat")
        if os.path.exists(predictor_path):
            blink_detector = BlinkDetector(predictor_path, ear_thresh=0.2, consecutive_frames=1)
            print("✅ 眨眼检测器已启用（活体检测）")
            logger.info("眨眼检测器已启用")
        else:
            print("⚠️ 未找到 shape_predictor_68_face_landmarks.dat，眨眼检测禁用")
            logger.warning("眨眼检测模型文件缺失")
    else:
        print("⚠️ dlib 未安装，眨眼检测禁用")
        logger.warning("dlib 未安装，眨眼检测禁用")

    cameraCapture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cameraCapture.isOpened():
        print("❌ 无法打开摄像头")
        logger.error("打卡时无法打开摄像头")
        return None

    print("请正面对准摄像头，稍等...")
    for _ in range(10):
        cameraCapture.read()

    success, frame = cameraCapture.read()
    if not success:
        print("❌ 无法读取摄像头画面")
        logger.error("打卡时无法读取摄像头画面")
        cameraCapture.release()
        return None

    # 稳定帧缓存
    stable_frames = {}          # {code: 连续命中帧数}
    REQUIRED_STABLE = 3         # 需要连续3帧识别到同一人
    blink_requested = False     # 是否已发起眨眼请求

    while success:
        display = frame.copy()
        faces = recognizer.app.get(frame)   # InsightFace 检测结果
        current_codes = []

        # 用于存储当前帧识别出的最佳员工（如果有多张人脸，只处理第一个）
        best_name = None
        best_code = None
        best_sim = 0.0
        best_bbox = None

        for face in faces:
            bbox = face.bbox.astype(int)
            code, sim = recognizer.recognize(frame, threshold=0.45)
            if code != -1:
                name = hr.get_name_with_code(code)
                if name:
                    if best_name is None or sim > best_sim:
                        best_name = name
                        best_code = code
                        best_sim = sim
                        best_bbox = bbox

        # 如果有人脸识别到已知员工
        if best_name:
            current_codes.append(best_code)
            # 更新稳定帧计数
            if best_code not in stable_frames:
                stable_frames[best_code] = 0
            stable_frames[best_code] += 1
            stable_cnt = stable_frames[best_code]

            # 确定当前的颜色和文字
            color = (0, 255, 255)   # 黄色（等待眨眼或稳定）
            label_text = f"{best_name} ({best_sim:.2f})"

            # 如果稳定帧达到要求，启动眨眼检测逻辑
            if stable_cnt >= REQUIRED_STABLE:
                if blink_detector is None:
                    # 无眨眼检测，直接成功
                    color = (0, 255, 0)
                    label_text = f"{best_name} (OK)"
                    cv2.rectangle(display, (best_bbox[0], best_bbox[1]), (best_bbox[2], best_bbox[3]), color, 2)
                    cv2.putText(display, label_text, (best_bbox[0], best_bbox[1]-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                    cv2.imshow("check in", display)
                    cv2.waitKey(1000)
                    cv2.destroyAllWindows()
                    cameraCapture.release()
                    logger.info(f"识别成功: name={best_name}, similarity={best_sim:.2f}")
                    return best_name
                else:
                    # 需要眨眼活体检测
                    if not blink_requested:
                        blink_requested = True
                        print("✅ 识别成功，请眨眼一次以完成打卡")
                    # 检测眨眼
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    blinked, _ = blink_detector.detect(gray)
                    if blinked:
                        print("👁️ 眨眼检测通过，打卡成功！")
                        color = (0, 255, 0)
                        label_text = f"{best_name} (Live OK)"
                        cv2.rectangle(display, (best_bbox[0], best_bbox[1]), (best_bbox[2], best_bbox[3]), color, 2)
                        cv2.putText(display, label_text, (best_bbox[0], best_bbox[1]-10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                        cv2.imshow("check in", display)
                        cv2.waitKey(1000)
                        cv2.destroyAllWindows()
                        cameraCapture.release()
                        logger.info(f"识别成功（眨眼验证通过）: name={best_name}, similarity={best_sim:.2f}")
                        return best_name
                    else:
                        # 未眨眼，显示提示
                        color = (0, 255, 255)
                        label_text = f"{best_name} (Please blink)"
            else:
                # 稳定帧不足
                color = (0, 255, 255)
                label_text = f"{best_name} (Stabilizing {stable_cnt}/{REQUIRED_STABLE})"

            # 绘制框和文字
            if best_bbox is not None:
                cv2.rectangle(display, (best_bbox[0], best_bbox[1]), (best_bbox[2], best_bbox[3]), color, 2)
                cv2.putText(display, label_text, (best_bbox[0], best_bbox[1]-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        else:
            # 未识别到已知员工，重置所有状态
            for k in list(stable_frames.keys()):
                stable_frames[k] = 0
            blink_requested = False
            # 显示所有检测到的未知人脸（红色框）
            for face in faces:
                bbox = face.bbox.astype(int)
                cv2.rectangle(display, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 0, 255), 2)
                cv2.putText(display, "Unknown", (bbox[0], bbox[1]-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # 如果眨眼检测已请求但尚未检测到眨眼，在屏幕顶部显示提示
        if blink_requested and blink_detector is not None:
            cv2.putText(display, "Please blink your eyes to verify", (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

        cv2.imshow("check in", display)
        key = cv2.waitKey(1) & 0xFF
        if key == ESC_KEY:
            break

        success, frame = cameraCapture.read()

    cv2.destroyAllWindows()
    cameraCapture.release()
    logger.warning("打卡未成功：用户手动退出或摄像头读取中断")
    return None