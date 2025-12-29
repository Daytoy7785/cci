import base64
import requests
import json
from typing import Dict, Any, Optional
from config import GLM4V_API_KEY, GLM4V_API_URL, GLM4V_MODEL


class GLM4VAPI:
    """GLM-4V API 封装"""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or GLM4V_API_KEY
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def encode_image_to_base64(self, image_path: str) -> str:
        """将图片编码为base64"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def extract_certificate_info(self, image_path: str) -> Dict[str, Any]:
        """提取证书信息"""
        try:
            # 编码图片
            image_base64 = self.encode_image_to_base64(image_path)

            # 构造提示词
            prompt = """请从这张竞赛证书图片中提取以下信息，以JSON格式返回：
            {
                "student_department": "学生所在学院",
                "competition_name": "竞赛项目",
                "student_id": "学号（13位数字）",
                "student_name": "学生姓名",
                "award_category": "获奖类别（国家级、省级）",
                "award_level": "获奖等级（一等奖、二等奖、三等奖、金奖、银奖、铜奖、优秀奖）",
                "competition_type": "竞赛类型（A类、B类）",
                "organizer": "主办单位",
                "award_date": "获奖时间（格式：YYYY-MM）",
                "advisor": "指导教师"
            }

            注意：
            1. 如果某个字段无法识别，请返回空字符串
            2. 学号必须是13位数字
            3. 获奖时间格式为YYYY-MM
            4. 只返回JSON，不要有其他内容"""

            # 构造请求
            payload = {
                "model": GLM4V_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_base64}"
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 1000
            }

            # 发送请求
            response = requests.post(
                GLM4V_API_URL,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            # 检查响应状态码
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
            
                # 提取JSON部分
                try:
                    # 查找JSON开始和结束位置
                    start = content.find('{')
                    end = content.rfind('}') + 1
                    if start != -1 and end != 0:
                        json_str = content[start:end]
                        extracted_data = json.loads(json_str)
            
                        # 验证数据格式
                        required_fields = [
                            "student_department", "competition_name", "student_id",
                            "student_name", "award_category", "award_level",
                            "competition_type", "organizer", "award_date", "advisor",
                        ]
            
                        for field in required_fields:
                            if field not in extracted_data:
                                extracted_data[field] = ""
            
                        return {
                            "success": True,
                            "data": extracted_data,
                            "raw_response": content
                        }
                    else:
                        return {
                            "success": False,
                            "error": "未找到有效的JSON数据",
                            "raw_response": content
                        }
                except json.JSONDecodeError as e:
                    return {
                        "success": False,
                        "error": f"JSON解析失败: {str(e)}",
                        "raw_response": content
                    }
            elif response.status_code == 403:
                return {
                    "success": False,
                    "error": f"API访问被拒绝 (403): 可能是API密钥无效或权限不足",
                    "raw_response": response.text
                }
            elif response.status_code == 401:
                return {
                    "success": False,
                    "error": f"API认证失败 (401): API密钥可能不正确",
                    "raw_response": response.text
                }
            elif response.status_code == 429:
                return {
                    "success": False,
                    "error": f"API请求频率超限 (429): 请稍后重试",
                    "raw_response": response.text
                }
            else:
                return {
                    "success": False,
                    "error": f"API请求失败: {response.status_code}",
                    "raw_response": response.text
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"提取失败: {str(e)}"
            }


# 备用API（示例，可根据需要实现）
class BaiduOCRAPI:
    """百度OCR API封装"""
    pass


class LocalModel:
    """本地模型封装"""
    pass