from datetime import datetime
from loguru import logger
from cloud.app.database.db_client import DbClient
from cloud.app.database.models import TelemetryModel, DetectionModel
from cloud.app.core.response import success_response, error_response


class TelemetryService:
    """遥测数据服务：处理 IMU 数据和检测结果的存储与查询"""

    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    def save_imu_data(self, device_id: str, imu_data: dict) -> dict:
        """保存 IMU 惯性测量数据到数据库"""
        telemetry = TelemetryModel(
            device_id=device_id,
            timestamp=datetime.now(),
            imu_accel_x=imu_data.get("accel_x", 0.0),
            imu_accel_y=imu_data.get("accel_y", 0.0),
            imu_accel_z=imu_data.get("accel_z", 0.0),
            imu_gyro_x=imu_data.get("gyro_x", 0.0),
            imu_gyro_y=imu_data.get("gyro_y", 0.0),
            imu_gyro_z=imu_data.get("gyro_z", 0.0),
            roll=imu_data.get("roll", 0.0),
            pitch=imu_data.get("pitch", 0.0),
            yaw=imu_data.get("yaw", 0.0),
        )
        self.db_client.create(telemetry)
        logger.debug(f"[Telemetry] IMU saved for {device_id}")
        return success_response(msg="IMU data saved")

    def get_telemetry_history(self, device_id: str, limit: int = 100) -> dict:
        """查询指定设备的遥测数据历史记录"""
        telemetry_list = self.db_client.get_all(
            TelemetryModel,
            filters={"device_id": device_id},
            limit=limit,
        )
        results = []
        for t in telemetry_list:
            results.append({
                "id": t.id,
                "device_id": t.device_id,
                "timestamp": t.timestamp.isoformat(),
                "imu_accel_x": t.imu_accel_x,
                "imu_accel_y": t.imu_accel_y,
                "imu_accel_z": t.imu_accel_z,
                "imu_gyro_x": t.imu_gyro_x,
                "imu_gyro_y": t.imu_gyro_y,
                "imu_gyro_z": t.imu_gyro_z,
                "roll": t.roll,
                "pitch": t.pitch,
                "yaw": t.yaw,
            })
        return success_response(data=results)

    def save_detection(self, device_id: str, detection_data: dict) -> dict:
        """保存单个目标检测结果到数据库"""
        detection = DetectionModel(
            device_id=device_id,
            timestamp=datetime.now(),
            class_name=detection_data.get("class_name", ""),
            confidence=detection_data.get("confidence", 0.0),
            bbox_x=detection_data.get("bbox_x", 0.0),
            bbox_y=detection_data.get("bbox_y", 0.0),
            bbox_w=detection_data.get("bbox_w", 0.0),
            bbox_h=detection_data.get("bbox_h", 0.0),
        )
        self.db_client.create(detection)
        logger.debug(f"[Telemetry] Detection saved for {device_id}: {detection_data.get('class_name')} conf={detection_data.get('confidence', 0):.2f}")
        return success_response(msg="Detection saved")

    def get_detection_history(self, device_id: str, limit: int = 100) -> dict:
        """查询指定设备的检测结果历史记录"""
        detections = self.db_client.get_all(
            DetectionModel,
            filters={"device_id": device_id},
            limit=limit,
        )
        results = []
        for d in detections:
            results.append({
                "id": d.id,
                "device_id": d.device_id,
                "timestamp": d.timestamp.isoformat(),
                "class_name": d.class_name,
                "confidence": d.confidence,
                "bbox_x": d.bbox_x,
                "bbox_y": d.bbox_y,
                "bbox_w": d.bbox_w,
                "bbox_h": d.bbox_h,
            })
        return success_response(data=results)
