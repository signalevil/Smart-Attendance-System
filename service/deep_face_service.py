"""
深度人脸识别服务（基于 InsightFace）
提供：MTCNN 人脸检测 + ArcFace 特征提取 + 余弦相似度比对
"""
import os
import pickle
import time
import numpy as np
import cv2
from insightface.app import FaceAnalysis
from scipy.spatial.distance import cosine
from util.logger import get_logger

logger = get_logger("deep_face")

class DeepFaceRecognizer:
    def __init__(self, model_name='buffalo_l', root='~/.insightface', ctx_id=0, det_size=(640, 640)):
        """
        初始化 InsightFace 模型
        :param model_name: 'buffalo_l'(高精度) / 'antelopev2'(速度与精度平衡) / 'mobilev2'(轻量)
        :param root: 模型下载目录
        :param ctx_id: GPU 设备 ID，-1 表示 CPU
        :param det_size: 检测图像尺寸
        """
        start_time = time.time()
        self.app = FaceAnalysis(name=model_name, root=root, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])
        self.app.prepare(ctx_id=ctx_id, det_size=det_size)
        elapsed = time.time() - start_time
        logger.info(f"InsightFace模型加载耗时 {elapsed:.2f}s")

        self.feature_db = {}      # {特征码: 特征向量 (numpy array)}
        self.feature_path = "data/face_features.pkl"

    def extract(self, img_bgr):
        """
        从 BGR 图像中提取人脸特征向量
        :return: (人脸框, 特征向量) 或 (None, None)
        """
        faces = self.app.get(img_bgr)
        if len(faces) == 0:
            return None, None
        # 取第一个人脸（置信度最高）
        face = faces[0]
        embedding = face.normed_embedding   # 512维归一化向量
        bbox = face.bbox.astype(int)
        return bbox, embedding

    def register_face(self, code, img_bgr):
        """注册员工：提取特征向量并存入内存数据库"""
        _, feature = self.extract(img_bgr)
        if feature is not None:
            self.feature_db[code] = feature
            self.save_features()
            return True
        return False

    def recognize(self, img_bgr, threshold=0.45):
        """
        识别图像中的人脸
        :param threshold: 余弦相似度阈值，大于此值认为匹配成功（0~1，越大越严格）
        :return: (特征码, 相似度) 或 (-1, 0)
        """
        start_time = time.time()
        _, feature = self.extract(img_bgr)
        if feature is None or len(self.feature_db) == 0:
            elapsed_ms = (time.time() - start_time) * 1000
            logger.debug(f"单帧识别耗时 {elapsed_ms:.1f}ms, 无特征或无数据库")
            return -1, 0.0

        best_code = -1
        best_sim = -1.0
        for code, db_feat in self.feature_db.items():
            sim = 1 - cosine(feature, db_feat)   # 余弦相似度，值越大越相似
            if sim > best_sim:
                best_sim = sim
                best_code = code

        elapsed_ms = (time.time() - start_time) * 1000

        if best_sim >= threshold:
            logger.debug(f"单帧识别耗时 {elapsed_ms:.1f}ms, 结果code={best_code}, sim={best_sim:.3f}")
            return best_code, best_sim
        else:
            logger.debug(f"单帧识别耗时 {elapsed_ms:.1f}ms, 未匹配到 (best_sim={best_sim:.3f})")
            return -1, best_sim

    def save_features(self, path=None):
        if path is None:
            path = self.feature_path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(self.feature_db, f)

    def load_features(self, path=None):
        if path is None:
            path = self.feature_path
        if os.path.exists(path):
            with open(path, 'rb') as f:
                self.feature_db = pickle.load(f)
            print(f"已加载 {len(self.feature_db)} 个人脸特征")
            logger.info(f"已加载 {len(self.feature_db)} 个人脸特征")

    def remove_feature(self, code):
        """删除指定员工的特征向量"""
        if code in self.feature_db:
            del self.feature_db[code]
            self.save_features()
            return True
        return False