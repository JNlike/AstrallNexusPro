"""ZLMediaKit 流媒体服务器回调路由：处理推流、拉流、鉴权等事件通知"""
from fastapi import APIRouter, Body
from loguru import logger

router = APIRouter(prefix="/api/v1/hook")


@router.post("/on_publish")
async def handle_on_publish(data: dict = Body(...)):
    """推流回调：当有新流推送到 ZLM 时触发"""
    stream_id = data.get("streamId")
    app = data.get("app")
    stream = data.get("stream")
    logger.info(f"Stream published: {stream_id} (app={app}, stream={stream})")
    return {"code": 0, "msg": "success"}


@router.post("/on_play")
async def handle_on_play(data: dict = Body(...)):
    """拉流回调：当有客户端请求播放流时触发"""
    stream_id = data.get("streamId")
    client_ip = data.get("clientIp")
    logger.info(f"Stream played: {stream_id} from {client_ip}")
    return {"code": 0, "msg": "success"}


@router.post("/on_stream_not_found")
async def handle_stream_not_found(data: dict = Body(...)):
    """流未找到回调：客户端请求的流不存在时触发"""
    stream_id = data.get("streamId")
    logger.warning(f"Stream not found: {stream_id}")
    return {"code": 0, "msg": "success"}


@router.post("/on_stream_none_reader")
async def handle_stream_none_reader(data: dict = Body(...)):
    """无观众回调：流没有任何观看者时触发，可用于自动停止推流"""
    stream_id = data.get("streamId")
    logger.info(f"No readers for stream: {stream_id}, may stop stream")
    return {"code": 0, "msg": "success"}


@router.post("/on_recv_rtsp_auth")
async def handle_recv_rtsp_auth(data: dict = Body(...)):
    """RTSP 鉴权回调"""
    return {"code": 0, "msg": "success", "data": {"secret": ""}}


@router.post("/on_rtsp_realm")
async def handle_rtsp_realm(data: dict = Body(...)):
    """RTSP 域回调"""
    return {"code": 0, "msg": "success", "data": {"realm": "AstrallNexus"}}


@router.post("/on_server_started")
async def handle_server_started(data: dict = Body(...)):
    """ZLM 服务器启动回调"""
    logger.info("ZLMediaKit server started")
    return {"code": 0, "msg": "success"}


@router.post("/on_server_exited")
async def handle_server_exited(data: dict = Body(...)):
    """ZLM 服务器退出回调"""
    logger.warning("ZLMediaKit server exited")
    return {"code": 0, "msg": "success"}
