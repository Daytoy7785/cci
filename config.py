import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 基础配置
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# 数据库配置
DATABASE_URL = f"sqlite:///{DATA_DIR}/certificates.db"

# 文件上传配置
UPLOAD_FOLDER = DATA_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.bmp'}

# API配置
GLM4V_API_KEY = os.getenv("GLM4V_API_KEY", "your_api_key_here")
GLM4V_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
GLM4V_MODEL = "glm-4v-plus"

# 系统配置
SUBMISSION_DEADLINE = None  # 截止时间，可通过管理员设置