import httpx
from loguru import logger
from cloud.app.config import settings


class ZlmApiClient:
    """ZLMediaKit API 客户端：封装与流媒体服务器的 HTTP 交互"""

    def __init__(self):
        self.base_url = settings.zlm.url    # ZLM API 地址
        self.secret = settings.zlm.secret    # API 密钥

    async def _request(self, method: str, path: str, params: dict = None, data: dict = None) -> dict:
        """发送 HTTP 请求到 ZLM API"""
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient() as client:
                if method == "GET":
                    response = await client.get(url, params=params, headers=headers)
                else:
                    response = await client.post(url, params=params, json=data, headers=headers)

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"ZLM API request failed: {response.status_code} - {response.text}")
                    return {"code": -1, "msg": "ZLM API error"}
        except Exception as e:
            logger.error(f"ZLM API request exception: {e}")
            return {"code": -1, "msg": str(e)}

    async def get_media_list(self) -> dict:
        """获取所有媒体流列表"""
        return await self._request("GET", "/index/api/getMediaList")

    async def is_media_online(self, stream_id: str) -> bool:
        """检查指定流是否在线"""
        result = await self._request("GET", "/index/api/isMediaOnline", params={"streamId": stream_id})
        return result.get("code") == 0

    async def close_stream(self, stream_id: str) -> dict:
        """关闭指定流"""
        return await self._request("POST", "/index/api/close_streams", data={"streamIds": [stream_id]})

    async def add_stream_proxy(self, url: str, app: str = "live", stream: str = None) -> dict:
        """添加流代理（拉流转发）"""
        data = {"url": url, "app": app}
        if stream:
            data["stream"] = stream
        return await self._request("POST", "/index/api/addStreamProxy", data=data)

    async def start_record(self, stream_id: str) -> dict:
        """开始录制指定流"""
        return await self._request("POST", "/index/api/startRecord", data={"streamId": stream_id})

    async def stop_record(self, stream_id: str) -> dict:
        """停止录制指定流"""
        return await self._request("POST", "/index/api/stopRecord", data={"streamId": stream_id})

    async def get_stream_info(self, stream_id: str) -> dict:
        """获取指定流的详细信息"""
        return await self._request("GET", "/index/api/getStreamInfo", params={"streamId": stream_id})
