import streamlit as st
from PIL import Image
import pdf2image
import os
import tempfile
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path

from database import Certificate, CertificateStatus, ExtractionMethod, engine
from sqlmodel import Session, select
from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from api_integration import GLM4VAPI


def allowed_file(filename: str) -> bool:
    """检查文件类型是否允许"""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def save_uploaded_file(uploaded_file, user_id: int) -> Optional[Dict[str, Any]]:
    """保存上传的文件"""
    try:
        if uploaded_file.size > MAX_FILE_SIZE:
            return {"success": False, "message": "文件大小超过10MB限制"}

        if not allowed_file(uploaded_file.name):
            return {"success": False, "message": "不支持的文件格式"}

        # 创建用户目录
        user_dir = UPLOAD_FOLDER / str(user_id)
        user_dir.mkdir(exist_ok=True)

        # 生成唯一文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = Path(uploaded_file.name).suffix
        filename = f"{timestamp}{ext}"
        file_path = user_dir / filename

        # 保存文件
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getvalue())

        return {
            "success": True,
            "file_path": str(file_path),
            "file_name": uploaded_file.name,
            "file_type": ext.lower(),
            "file_size": uploaded_file.size
        }

    except Exception as e:
        return {"success": False, "message": f"文件保存失败: {str(e)}"}


def pdf_to_image(pdf_path: str) -> Optional[str]:
    """将PDF转换为图片"""
    try:
        images = pdf2image.convert_from_path(pdf_path)
        if images:
            # 保存第一页为图片
            temp_img = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
            images[0].save(temp_img.name, 'JPEG')
            return temp_img.name
        return None
    except Exception as e:
        error_msg = str(e)
        if "poppler" in error_msg.lower() or "unable to get page count" in error_msg.lower():
            st.error("PDF转换失败: 系统缺少poppler库。请安装poppler:")
            st.error("- Windows: 下载并安装poppler，然后将其添加到系统PATH中")
            st.error("- 或者使用: conda install -c conda-forge poppler")
            st.error("- 或者使用: 在Windows上从 https://github.com/oschwartz10612/poppler-windows/releases/ 下载并配置")
        else:
            st.error(f"PDF转换失败: {str(e)}")
        return None


def display_certificate(file_path: str):
    """显示证书预览"""
    try:
        file_ext = Path(file_path).suffix.lower()

        if file_ext == '.pdf':
            # PDF转换为图片显示
            temp_img_path = pdf_to_image(file_path)
            if temp_img_path:
                img = Image.open(temp_img_path)
                st.image(img, caption="证书预览（PDF第一页）")
                # 清理临时文件
                os.unlink(temp_img_path)
        else:
            # 直接显示图片
            img = Image.open(file_path)
            st.image(img, caption="证书预览")

    except Exception as e:
        st.error(f"预览失败: {str(e)}")


def extract_certificate_info(file_path: str) -> Dict[str, Any]:
    """提取证书信息"""
    # 初始化GLM-4V API
    api = GLM4VAPI()

    # 如果是PDF，先转换为图片
    file_ext = Path(file_path).suffix.lower()
    if file_ext == '.pdf':
        temp_img_path = pdf_to_image(file_path)
        if temp_img_path:
            result = api.extract_certificate_info(temp_img_path)
            os.unlink(temp_img_path)
            return result
        else:
            return {"success": False, "error": "PDF转换失败"}
    else:
        return api.extract_certificate_info(file_path)


def create_certificate_draft(user_info: dict, file_info: dict,
                             extracted_data: dict) -> dict:
    """创建证书草稿"""
    try:
        with Session(engine) as session:
            cert = Certificate(
                submitter_id=user_info["user_id"],
                submitter_role=user_info["role"],
                student_id=extracted_data.get("student_id", ""),
                student_name=extracted_data.get("student_name", ""),
                department=extracted_data.get("student_department", ""),
                competition_name=extracted_data.get("competition_name", ""),
                award_category=extracted_data.get("award_category", ""),
                award_level=extracted_data.get("award_level", ""),
                competition_type=extracted_data.get("competition_type", ""),
                organizer=extracted_data.get("organizer", ""),
                award_date=extracted_data.get("award_date", ""),
                advisor=extracted_data.get("advisor", ""),
                file_path=file_info["file_path"],
                extraction_method=ExtractionMethod.GLM4V,
                status=CertificateStatus.DRAFT,
                created_at=datetime.now()
            )

            session.add(cert)
            session.commit()

            return {
                "success": True,
                "cert_id": cert.cert_id,
                "message": "草稿保存成功"
            }

    except Exception as e:
        return {"success": False, "message": f"保存失败: {str(e)}"}


def submit_certificate(cert_id: int) -> dict:
    """提交证书"""
    try:
        with Session(engine) as session:
            cert = session.exec(
                select(Certificate).where(Certificate.cert_id == cert_id)
            ).first()

            if not cert:
                return {"success": False, "message": "证书不存在"}

            # 验证必填字段
            required_fields = ["student_id", "student_name", "advisor"]
            missing_fields = []

            for field in required_fields:
                value = getattr(cert, field, "")
                if not value or not value.strip():
                    missing_fields.append(field)

            if missing_fields:
                return {
                    "success": False,
                    "message": f"请填写以下必填字段: {', '.join(missing_fields)}"
                }

            # 验证学号格式
            if cert.submitter_role == "student" and len(cert.student_id) != 13:
                return {"success": False, "message": "学号必须是13位数字"}

            # 更新状态
            cert.status = CertificateStatus.SUBMITTED
            cert.submitted_at = datetime.now()
            session.commit()

            return {"success": True, "message": "提交成功"}

    except Exception as e:
        return {"success": False, "message": f"提交失败: {str(e)}"}