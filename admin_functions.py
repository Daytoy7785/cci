import streamlit as st
import pandas as pd
from sqlmodel import Session, select
from database import User, Certificate, SystemConfig, UserRole, CertificateStatus, engine
from typing import List, Dict, Any
from datetime import datetime
from typing import Optional

import io


def get_all_users() -> List[User]:
    """获取所有用户"""
    with Session(engine) as session:
        users = session.exec(select(User)).all()
        return users


def get_all_certificates() -> List[Certificate]:
    """获取所有证书"""
    with Session(engine) as session:
        certificates = session.exec(select(Certificate)).all()
        return certificates


def update_user_status(user_id: int, is_active: bool) -> bool:
    """更新用户状态"""
    try:
        with Session(engine) as session:
            user = session.exec(
                select(User).where(User.user_id == user_id)
            ).first()

            if user:
                user.is_active = is_active
                session.commit()
                return True
            return False
    except:
        return False


def reset_user_password(user_id: int, new_password: str) -> bool:
    """重置用户密码"""
    try:
        from auth import get_password_hash

        with Session(engine) as session:
            user = session.exec(
                select(User).where(User.user_id == user_id)
            ).first()

            if user:
                user.password_hash = get_password_hash(new_password)
                session.commit()
                return True
            return False
    except:
        return False



def edit_user_info(user_id: int, name: str = None, department: str = None, email: str = None) -> bool:
    """编辑用户信息"""
    try:
        with Session(engine) as session:
            user = session.exec(
                select(User).where(User.user_id == user_id)
            ).first()

            if user:
                if name is not None:
                    user.name = name
                if department is not None:
                    user.department = department
                if email is not None:
                    user.email = email
                session.commit()
                return True
            return False
    except:
        return False


def import_users_from_excel(file) -> Dict[str, Any]:
    """从Excel导入用户"""
    try:
        # 读取Excel文件
        df = pd.read_excel(file)

        # 检查必要列
        required_columns = ["学（工）号", "姓名", "角色类型", "单位", "邮箱"]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            return {
                "success": False,
                "message": f"缺少必要列: {', '.join(missing_columns)}"
            }

        results = {
            "total": len(df),
            "success": 0,
            "failed": 0,
            "duplicate": 0,
            "details": []
        }

        from auth import get_password_hash

        with Session(engine) as session:
            for index, row in df.iterrows():
                try:
                    account_id = str(row["学（工）号"]).strip()
                    name = str(row["姓名"]).strip()
                    role_str = str(row["角色类型"]).strip()
                    department = str(row["单位"]).strip()
                    email = str(row["邮箱"]).strip()

                    # 验证角色
                    if role_str == "学生":
                        role = UserRole.STUDENT
                    elif role_str == "教师":
                        role = UserRole.TEACHER
                    elif role_str == "管理员":
                        role = UserRole.ADMIN
                    else:
                        raise ValueError(f"无效的角色类型: {role_str}")

                    # 检查是否已存在
                    existing = session.exec(
                        select(User).where(User.account_id == account_id)
                    ).first()

                    if existing:
                        results["duplicate"] += 1
                        results["details"].append({
                            "index": index + 2,  # Excel行号（从2开始）
                            "account_id": account_id,
                            "status": "重复",
                            "message": "账号已存在"
                        })
                        continue

                    # 生成初始密码
                    if "初始密码" in df.columns and pd.notna(row["初始密码"]):
                        password = str(row["初始密码"]).strip()
                    else:
                        password = account_id[-6:]  # 默认密码为账号后6位

                    # 创建用户
                    user = User(
                        account_id=account_id,
                        name=name,
                        role=role,
                        department=department,
                        email=email,
                        password_hash=get_password_hash(password),
                        created_by="admin_import"
                    )

                    session.add(user)
                    results["success"] += 1
                    results["details"].append({
                        "index": index + 2,
                        "account_id": account_id,
                        "status": "成功",
                        "message": f"密码: {password}"
                    })

                except Exception as e:
                    results["failed"] += 1
                    results["details"].append({
                        "index": index + 2,
                        "account_id": account_id if 'account_id' in locals() else "未知",
                        "status": "失败",
                        "message": str(e)
                    })

            session.commit()

        return {
            "success": True,
            "message": f"导入完成: 成功{results['success']}条，失败{results['failed']}条，重复{results['duplicate']}条",
            "results": results
        }

    except Exception as e:
        return {"success": False, "message": f"导入失败: {str(e)}"}


def export_certificates_to_excel() -> io.BytesIO:
    """导出证书数据到Excel"""
    certificates = get_all_certificates()

    # 转换为DataFrame
    data = []
    for cert in certificates:
        data.append({
            "提交者ID": cert.submitter_id,
            "提交者角色": cert.submitter_role,
            "学号": cert.student_id,
            "学生姓名": cert.student_name,
            "所在学院": cert.department,
            "竞赛项目": cert.competition_name,
            "获奖类别": cert.award_category,
            "获奖等级": cert.award_level,
            "竞赛类型": cert.competition_type,
            "主办单位": cert.organizer,
            "获奖时间": cert.award_date,
            "指导教师": cert.advisor,
            "状态": cert.status,
            "提交时间": cert.submitted_at.strftime("%Y-%m-%d %H:%M:%S") if cert.submitted_at else "",
            "创建时间": cert.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })

    df = pd.DataFrame(data)

    # 创建Excel文件
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='证书数据')

    output.seek(0)
    return output


def set_submission_deadline(deadline: datetime, admin_id: int) -> bool:
    """设置提交截止时间"""
    try:
        with Session(engine) as session:
            # 检查是否已存在
            config = session.exec(
                select(SystemConfig).where(SystemConfig.config_key == "submission_deadline")
            ).first()

            if config:
                config.config_value = deadline.isoformat()
                config.updated_at = datetime.now()
                config.updated_by = admin_id
            else:
                config = SystemConfig(
                    config_key="submission_deadline",
                    config_value=deadline.isoformat(),
                    description="证书提交截止时间",
                    updated_at=datetime.now(),
                    updated_by=admin_id
                )
                session.add(config)

            session.commit()
            return True

    except:
        return False


def get_submission_deadline() -> Optional[datetime]:
    """获取提交截止时间"""
    try:
        with Session(engine) as session:
            config = session.exec(
                select(SystemConfig).where(SystemConfig.config_key == "submission_deadline")
            ).first()

            if config and config.config_value:
                return datetime.fromisoformat(config.config_value)
            return None
    except:
        return None