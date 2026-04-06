from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
import requests
import json
import time
import astrbot.api.message_components as Comp


@register("ms_draw", "yourname", "魔搭AI绘图插件", "1.0.0")
class MSDrawPlugin(Star):
    def __init__(self, context: Context, config):
        super().__init__(context)
        self.config = config

        self.api_key = self.config.get("api_key")
        self.model = self.config.get("model", "Qwen/Qwen-Image")
        self.base_url = "https://api-inference.modelscope.cn/"

    @filter.command("画图")
    async def draw(self, event: AstrMessageEvent, prompt: str):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-ModelScope-Async-Mode": "true"
        }

        try:
            for i in range(3):
                response = requests.post(
                    f"{self.base_url}v1/images/generations",
                    headers=headers,
                    data=json.dumps({
                        "model": self.model,
                        "prompt": prompt
                    })
                )
                if response.status_code == 200:
                    break
                time.sleep(2)

            response.raise_for_status()
            task_id = response.json()["task_id"]

            yield event.plain_result("🎨 正在生成中...")

            max_try = 20
            count = 0

            while True:
                count += 1
                if count > max_try:
                    yield event.plain_result("⏱ 超时了，请重试")
                    break

                result = requests.get(
                    f"{self.base_url}v1/tasks/{task_id}",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "X-ModelScope-Task-Type": "image_generation"
                    }
                )

                data = result.json()
                status = data.get("task_status", "")

                if status in ["SUCCEED", "SUCCEEDED", "SUCCESS"]:
                    image_url = data.get("output_images", [None])[0]

                    yield event.chain_result([
                        Comp.Plain(f"生成完成: {prompt}\n"),
                        Comp.Image.fromURL(image_url)
                    ])
                    break

                elif status in ["FAILED", "FAIL"]:
                    yield event.plain_result("❌ 生成失败")
                    break

                time.sleep(3)

        except Exception as e:
            yield event.plain_result(f"报错: {str(e)}")
