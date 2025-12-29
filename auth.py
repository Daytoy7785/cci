import streamlit as st
from sqlmodel import Session, select
from database import User, UserRole, engine, create_session  # 添加 create_session 导入
import re
import bcrypt  # 直接使用bcrypt库

# ========== 角色映射字典 ==========
ROLE_MAPPING = {
    "学生": UserRole.STUDENT,
    "student": UserRole.STUDENT,
    "教师": UserRole.TEACHER,
    "teacher": UserRole.TEACHER,
    "管理员": UserRole.ADMIN,
    "admin": UserRole.ADMIN
}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码（使用bcrypt库）"""
    try:
        # 将密码和哈希值都转换为字节
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')

        # 使用bcrypt.checkpw验证密码
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        # 如果验证失败，返回False
        return False


def get_password_hash(password: str) -> str:
    """生成密码哈希（直接使用bcrypt库）"""
    # 将密码转换为字节
    password_bytes = password.encode('utf-8')

    # bcrypt库会自动处理超过72字节的密码
    # 生成盐并计算哈希值，rounds=12是默认的强度值
    hashed_bytes = bcrypt.hashpw(password_bytes, bcrypt.gensalt(rounds=12))

    # 将字节转换回字符串存储
    return hashed_bytes.decode('utf-8')


def validate_account_id(account_id: str, role: UserRole) -> bool:
    """验证学号/工号格式"""
    if role == UserRole.STUDENT:
        return len(account_id) == 13 and account_id.isdigit()
    elif role == UserRole.TEACHER:
        return len(account_id) == 8 and account_id.isdigit()
    return True  # 管理员没有格式限制


def validate_email(email: str) -> bool:
    """验证邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password: str) -> tuple[bool, str]:
    """验证密码强度，返回（是否有效，错误信息）"""
    # 检查最小长度（6位）
    if len(password) < 6:
        return False, "密码至少6位"

    # 检查最大长度（bcrypt最多72字节，这里设为50字符确保安全）
    if len(password) > 50:
        return False, "密码过长，请控制在50个字符以内"

    # 检查是否包含数字
    if not any(char.isdigit() for char in password):
        return False, "密码必须包含数字"

    # 检查是否包含字母
    if not any(char.isalpha() for char in password):
        return False, "密码必须包含字母"

    return True, "密码格式正确"


def register_user(account_id: str, name: str, role: str,
                  department: str, email: str, password: str) -> dict:
    """用户注册"""
    try:
        # ========== 第一步：角色转换 ==========
        role_key = role.strip().lower()  # 统一处理为小写并去除空格

        # 先尝试从映射字典查找
        if role_key in ROLE_MAPPING:
            user_role_enum = ROLE_MAPPING[role_key]
        else:
            # 如果不在字典中，尝试直接作为枚举值（兼容直接传入英文的情况）
            try:
                user_role_enum = UserRole(role_key)
            except ValueError:
                return {"success": False, "message": f"无效的角色类型: {role}"}

        # ========== 第二步：验证输入 ==========
        # 注意：这里传入的是转换后的枚举值，而不是原始字符串
        if not validate_account_id(account_id, user_role_enum):
            # 根据角色提供更明确的错误信息
            if user_role_enum == UserRole.STUDENT:
                expected_length = 13
            elif user_role_enum == UserRole.TEACHER:
                expected_length = 8
            else:
                expected_length = "8"  # 管理员默认8位
            return {"success": False, "message": f"{role}账号必须是{expected_length}位数字"}

        if not validate_email(email):
            return {"success": False, "message": "邮箱格式不正确"}

        # 密码验证
        password_valid, password_msg = validate_password(password)
        if not password_valid:
            return {"success": False, "message": password_msg}

        # ========== 修改这里：使用 create_session() ==========
        session = create_session()
        try:
            # 检查账号是否已存在
            existing_user = session.exec(
                select(User).where(User.account_id == account_id)
            ).first()
            if existing_user:
                return {"success": False, "message": "账号已存在"}

            # 检查邮箱是否已存在
            existing_email = session.exec(
                select(User).where(User.email == email)
            ).first()
            if existing_email:
                return {"success": False, "message": "邮箱已被注册"}

            # ========== 第三步：创建用户 ==========
            # 使用转换后的枚举值 user_role_enum
            new_user = User(
                account_id=account_id,
                name=name,
                role=user_role_enum,  # 这里使用转换后的枚举值
                department=department,
                email=email,
                password_hash=get_password_hash(password),  # 使用新的哈希函数
                created_by="self_register"
            )

            session.add(new_user)
            session.commit()

            return {"success": True, "message": "注册成功"}
        finally:
            session.close()

    except Exception as e:
        return {"success": False, "message": f"注册失败: {str(e)}"}


def authenticate_user(account_id: str, password: str) -> dict:
    """用户认证"""
    try:
        # ========== 修改这里：使用 create_session() ==========
        session = create_session()
        try:
            user = session.exec(
                select(User).where(User.account_id == account_id)
            ).first()

            if not user:
                return {"success": False, "message": "账号不存在，请先注册或联系管理员"}

            if not user.is_active:
                return {"success": False, "message": "账号已被禁用，请联系管理员"}

            if not verify_password(password, user.password_hash):
                return {"success": False, "message": "密码错误"}

            # 保存用户信息到session
            st.session_state.user = {
                "user_id": user.user_id,
                "account_id": user.account_id,
                "name": user.name,
                "role": user.role,
                "department": user.department,
                "email": user.email
            }
            st.session_state.authenticated = True

            return {"success": True, "message": "登录成功"}
        finally:
            session.close()

    except Exception as e:
        return {"success": False, "message": f"登录失败: {str(e)}"}


def logout():
    """用户登出"""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


def check_login():
    """检查登录状态"""
    if not st.session_state.get("authenticated", False):
        st.warning("请先登录")
        st.stop()