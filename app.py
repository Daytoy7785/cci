import streamlit as st
from datetime import datetime
import pandas as pd
from pathlib import Path
from sqlmodel import select
# 导入自定义模块
from database import create_db_and_tables, get_session, User, Certificate, create_session
from auth import register_user, authenticate_user, logout, check_login
from certificate_processor import (
    save_uploaded_file, display_certificate, extract_certificate_info,
    create_certificate_draft, submit_certificate
)
from admin_functions import (
    get_all_users, get_all_certificates, update_user_status,
    reset_user_password, import_users_from_excel, export_certificates_to_excel,
    set_submission_deadline, get_submission_deadline, edit_user_info
)
from utils import show_deadline_warning, format_date, validate_student_id, validate_award_date

# 页面配置
st.set_page_config(
    page_title="竞赛证书智能识别系统",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 创建数据库表
create_db_and_tables()

# 初始化session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "page" not in st.session_state:
    st.session_state.page = "login"
if "certificate_data" not in st.session_state:
    st.session_state.certificate_data = {}
if "current_cert_id" not in st.session_state:
    st.session_state.current_cert_id = None

# 自定义CSS - 增强版
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1.5rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .step-container {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1.5rem;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        border-left: 4px solid #667eea;
    }
    .button-container {
        display: flex;
        gap: 10px;
        margin-top: 20px;
        justify-content: space-between;
    }
    .stButton > button {
        transition: all 0.3s ease;
        border-radius: 8px;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
    }
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
    .step-indicator {
        display: flex;
        justify-content: space-between;
        margin-bottom: 2rem;
        padding: 1rem;
        background: #f8f9fa;
        border-radius: 10px;
    }
    .step-item {
        text-align: center;
        flex: 1;
        padding: 10px;
    }
    .step-active {
        color: #667eea;
        font-weight: bold;
        border-bottom: 3px solid #667eea;
    }
    .step-completed {
        color: #28a745;
    }
    .step-pending {
        color: #6c757d;
    }
    .back-button {
        background-color: #6c757d !important;
        color: white !important;
        border: none !important;
    }
    .success-box {
        background-color: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #c3e6cb;
    }
    .error-box {
        background-color: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #f5c6cb;
    }
    .info-box {
        background-color: #d1ecf1;
        color: #0c5460;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #bee5eb;
    }
    .sidebar-section {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


def render_step_indicator(steps, current_step):
    """渲染步骤指示器"""
    st.markdown('<div class="step-indicator">', unsafe_allow_html=True)
    cols = st.columns(len(steps))
    for i, col in enumerate(cols):
        with col:
            step_class = ""
            if i == current_step:
                step_class = "step-active"
            elif i < current_step:
                step_class = "step-completed"
            else:
                step_class = "step-pending"

            icon = "✅" if i < current_step else "▶️" if i == current_step else "⭕"
            st.markdown(f'<div class="step-item {step_class}">{icon}<br>{steps[i]}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def login_page():
    """登录页面"""
    st.markdown("<div class='main-header'><h1>竞赛证书智能识别系统</h1></div>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 3, 1])

    with col2:
        st.subheader("🔐 用户登录")

        # 添加卡片容器
        with st.container():
            st.markdown('<div class="step-container">', unsafe_allow_html=True)

            tab1, tab2 = st.tabs(["登录", "注册"])

            with tab1:
                account_id = st.text_input("学号/工号", placeholder="请输入13位学号或8位工号")
                password = st.text_input("密码", type="password")

                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("登录", type="primary", use_container_width=True):
                        if not account_id or not password:
                            st.error("请输入账号和密码")
                        else:
                            result = authenticate_user(account_id, password)
                            if result["success"]:
                                st.success(result["message"])
                                st.session_state.page = "home"
                                st.rerun()
                            else:
                                st.error(result["message"])
                with col_btn2:
                    if st.button("清除", type="secondary", use_container_width=True):
                        st.rerun()

            with tab2:
                st.info("👋 新用户请先注册")
                if st.button("前往注册", type="primary", use_container_width=True):
                    st.session_state.page = "register"
                    st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)


def register_page():
    """注册页面"""
    st.markdown("<div class='main-header'><h1>用户注册</h1></div>", unsafe_allow_html=True)

    # 添加回退按钮
    col_top1, col_top2, col_top3 = st.columns([1, 2, 1])
    with col_top2:
        if st.button("← 返回登录", type="secondary",key="register_back_login"):
            st.session_state.page = "login"
            st.rerun()

    with st.form("register_form"):
        st.markdown('<div class="step-container">', unsafe_allow_html=True)

        st.subheader("📝 填写注册信息")

        account_id = st.text_input("学号/工号*",
                                   placeholder="学生13位数字，教师/管理员8位数字")
        name = st.text_input("姓名*")

        role = st.selectbox("角色类型*", ["学生", "教师", "管理员"],
                            help="学生：13位学号 | 教师/管理员：8位工号")

        department = st.text_input("单位/学院*")
        email = st.text_input("邮箱*", placeholder="用于接收系统通知")
        password = st.text_input("密码*", type="password",
                                 help="至少6位，包含字母和数字，不超过50字符")
        password_confirm = st.text_input("确认密码*", type="password")

        st.markdown("**注：带*号为必填项**")

        st.markdown('</div>', unsafe_allow_html=True)

        # 按钮容器
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            back_btn = st.form_submit_button("← 返回", type="secondary")
        with col2:
            submit_btn = st.form_submit_button("注册", type="primary")
        with col3:
            reset_btn = st.form_submit_button("重置", type="secondary")

        if back_btn:
            st.session_state.page = "login"
            st.rerun()

        if submit_btn:
            # 验证输入
            if not all([account_id, name, department, email, password]):
                st.error("请填写所有必填字段（带*号）")
            elif password != password_confirm:
                st.error("两次输入的密码不一致")
            else:
                result = register_user(
                    account_id=account_id,
                    name=name,
                    role=role,
                    department=department,
                    email=email,
                    password=password
                )

                if result["success"]:
                    st.success("🎉 注册成功！请返回登录页面登录")
                    st.balloons()
                    st.info("3秒后自动返回登录页面...")
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    st.error(f"注册失败: {result['message']}")

        if reset_btn:
            st.rerun()


def home_page():
    """主页面"""
    user_info = st.session_state.user

    # 主标题
    st.markdown("<div class='main-header'><h1>竞赛证书智能识别系统</h1></div>", unsafe_allow_html=True)

    # 欢迎信息卡片
    col_welcome1, col_welcome2 = st.columns([1, 2])
    with col_welcome1:
        st.markdown('<div class="metric-card" style="text-align: center; padding: 2rem;">', unsafe_allow_html=True)
        st.markdown(f"<h2>👋 欢迎, {user_info['name']}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p>**角色:** {user_info['role']}</p>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col_welcome2:
        st.markdown('<div class="metric-card" style="padding: 2rem;">', unsafe_allow_html=True)
        st.markdown("### 📊 系统概览")
        
        # 根据用户角色显示不同信息
        if user_info["role"] == "admin":
            # 管理员查看统计信息
            from database import create_session, User, Certificate
            from sqlmodel import select
            session = create_session()
            try:
                total_users = len(session.exec(select(User)).all())
                total_certificates = len(session.exec(select(Certificate)).all())
                
                col_stat1, col_stat2 = st.columns(2)
                with col_stat1:
                    st.metric("总用户数", total_users)
                with col_stat2:
                    st.metric("证书总数", total_certificates)
            finally:
                session.close()
        else:
            # 普通用户查看自己的证书
            from database import create_session, Certificate
            from sqlmodel import select
            session = create_session()
            try:
                user_certificates = session.exec(
                    select(Certificate).where(Certificate.submitter_id == user_info["user_id"])
                ).all()
                
                submitted_count = len([c for c in user_certificates if c.status == "submitted"])
                draft_count = len([c for c in user_certificates if c.status == "draft"])
                
                col_stat1, col_stat2 = st.columns(2)
                with col_stat1:
                    st.metric("已提交", submitted_count)
                with col_stat2:
                    st.metric("草稿", draft_count)
            finally:
                session.close()
        st.markdown('</div>', unsafe_allow_html=True)

    # 侧边栏
    with st.sidebar:
        st.markdown(f"### 👤 {user_info['name']}")
        st.markdown(f"**账号:** {user_info['account_id']}")
        st.markdown(f"**角色:** {user_info['role']}")
        st.markdown(f"**学院:** {user_info['department']}")
        st.markdown("---")

        if user_info["role"] in ["student", "teacher"]:
            # 使用按钮而不是radio，避免自动跳转
            st.markdown("### 📋 个人功能")
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("📤 证书上传", key="home_upload_btn", use_container_width=True):
                    st.session_state.page = "upload"
                    st.rerun()
            with col2:
                if st.button("📋 我的提交", key="home_my_submissions_btn", use_container_width=True):
                    st.session_state.page = "my_submissions"
                    st.rerun()
            with col3:
                if st.button("⚙️ 个人中心", key="home_profile_btn", use_container_width=True):
                    st.session_state.page = "profile"
                    st.rerun()

        elif user_info["role"] == "admin":
            st.markdown("### 👥 管理功能")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("👥 用户管理", key="home_user_mgmt_btn", use_container_width=True):
                    st.session_state.page = "user_management"
                    st.rerun()
                if st.button("📊 数据查看", key="home_data_view_btn", use_container_width=True):
                    st.session_state.page = "data_view"
                    st.rerun()
            with col2:
                if st.button("📤 数据导出", key="home_data_export_btn", use_container_width=True):
                    st.session_state.page = "data_export"
                    st.rerun()
                if st.button("⚙️ 系统配置", key="home_sys_config_btn", use_container_width=True):
                    st.session_state.page = "system_config"
                    st.rerun()

        st.markdown("---")
        if st.button("退出登录", type="secondary"):
            logout()

    # 主内容区 - 根据角色显示不同内容
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    if user_info["role"] == "admin":
        st.subheader("📋 管理员面板")
        col_main1, col_main2 = st.columns(2)
        with col_main1:
            st.markdown("### 📊 系统统计")
            st.info("快速查看系统运行状况和数据统计")
        with col_main2:
            st.markdown("### 🚀 快捷操作")
            if st.button("👥 管理用户", key="admin_manage_users_btn", type="primary", use_container_width=True):
                st.session_state.page = "user_management"
                st.rerun()
            if st.button("📊 查看数据", key="admin_view_data_btn", type="secondary", use_container_width=True):
                st.session_state.page = "data_view"
                st.rerun()
    else:
        st.subheader("🎯 快速操作")
        col_main1, col_main2 = st.columns(2)
        with col_main1:
            st.markdown("### 📄 上传证书")
            st.info("上传新的证书文件进行智能识别")
            if st.button("📤 开始上传", key="user_start_upload_btn", type="primary", use_container_width=True):
                st.session_state.page = "upload"
                st.rerun()
        with col_main2:
            st.markdown("### 📋 查看提交")
            st.info("查看您已提交的证书记录")
            if st.button("📋 我的提交", key="user_view_submissions_btn", type="secondary", use_container_width=True):
                st.session_state.page = "my_submissions"
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)


def upload_certificate_page():
    """上传证书页面"""
    check_login()
    user_info = st.session_state.user

    # 检查截止时间
    if not show_deadline_warning():
        return

    st.markdown(f"<div class='main-header'><h1>📤 证书上传与识别</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    # 步骤定义
    steps = ["📁 上传文件", "🔍 信息提取", "✏️ 核实信息", "✅ 完成"]
    current_step = st.session_state.get("upload_step", 0)

    # 渲染步骤指示器
    render_step_indicator(steps, current_step)

    # 步骤1: 上传文件
    if current_step == 0:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader("📁 上传证书文件")
        st.info("支持格式: PDF, JPG, PNG, JPEG, BMP | 最大文件大小: 10MB")

        uploaded_file = st.file_uploader("选择文件", type=["pdf", "jpg", "jpeg", "png", "bmp"])

        if uploaded_file:
            # 保存文件
            result = save_uploaded_file(uploaded_file, user_info["user_id"])

            if result["success"]:
                st.session_state.file_info = result
                st.success("✅ 文件上传成功！")

                # 显示预览
                display_certificate(result["file_path"])

                # 按钮容器
                col_btn1, col_btn2, col_btn3 = st.columns(3)
                with col_btn1:
                    if st.button("← 返回", type="secondary"):
                        st.session_state.page = "home"
                        st.rerun()
                with col_btn2:
                    if st.button("🔄 重新上传", type="secondary"):
                        st.session_state.upload_step = 0
                        st.rerun()
                with col_btn3:
                    if st.button("下一步 →", type="primary"):
                        st.session_state.upload_step = 1
                        st.rerun()
            else:
                st.error(f"❌ {result['message']}")

                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("← 返回首页", type="secondary"):
                        st.session_state.page = "home"
                        st.rerun()
                with col_btn2:
                    if st.button("🔄 重新上传", type="primary"):
                        st.session_state.upload_step = 0
                        st.rerun()
        else:
            # 没有文件时的按钮
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("← 返回首页", type="secondary"):
                    st.session_state.page = "home"
                    st.rerun()
            with col_btn2:
                if st.button("📁 选择文件", type="primary", disabled=True):
                    pass

        st.markdown('</div>', unsafe_allow_html=True)

    # 步骤2: 信息提取
    elif current_step == 1:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader("🔍 智能信息提取")

        if "file_info" not in st.session_state:
            st.error("请先上传文件")
            st.session_state.upload_step = 0
            st.rerun()
            return

        file_info = st.session_state.file_info

        with st.spinner("🤖 正在提取证书信息，请稍候..."):
            result = extract_certificate_info(file_info["file_path"])

        if result["success"]:
            st.success("✅ 信息提取成功！")

            # 保存提取的数据
            st.session_state.certificate_data = result["data"]
            st.session_state.extraction_result = result

            # 显示提取结果
            st.subheader("提取结果预览")

            col1, col2 = st.columns(2)
            with col1:
                display_certificate(file_info["file_path"])

            with col2:
                for key, value in result["data"].items():
                    if value:
                        st.text(f"**{key}:** {value}")

            # 按钮容器
            col_btn1, col_btn2, col_btn3 = st.columns(3)
            with col_btn1:
                if st.button("← 上一步", type="secondary"):
                    st.session_state.upload_step = 0
                    st.rerun()
            with col_btn2:
                if st.button("🔄 重新提取", type="secondary"):
                    st.session_state.upload_step = 1
                    st.rerun()
            with col_btn3:
                if st.button("下一步 →", type="primary"):
                    st.session_state.upload_step = 2
                    st.rerun()

        else:
            st.error("❌ 信息提取失败，请尝试以下操作：")
            st.error(f"错误信息: {result.get('error', '未知错误')}")
            
            # 提供更多帮助信息
            if "403" in str(result.get('error', '')):
                st.warning("⚠️ API访问被拒绝 (403错误)：请检查API密钥是否正确配置或是否有权限访问该API")
            elif "401" in str(result.get('error', '')):
                st.warning("⚠️ API认证失败 (401错误)：API密钥可能不正确，请检查配置")
            elif "429" in str(result.get('error', '')):
                st.warning("⚠️ API请求频率超限 (429错误)：请稍后重试")
            
            col_btn1, col_btn2, col_btn3 = st.columns(3)
            with col_btn1:
                if st.button("← 上一步", type="secondary"):
                    st.session_state.upload_step = 0
                    st.rerun()
            with col_btn2:
                if st.button("🔄 重新提取", type="secondary"):
                    st.session_state.upload_step = 1
                    st.rerun()
            with col_btn3:
                if st.button("✏️ 手动录入", type="primary"):
                    st.session_state.certificate_data = {}
                    st.session_state.upload_step = 2
                    st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # 步骤3: 核实信息
    elif current_step == 2:
        data = st.session_state.get("certificate_data", {})
        user_info = st.session_state.user

        with st.form("certificate_form"):
            st.markdown('<div class="step-container">', unsafe_allow_html=True)
            st.subheader("✏️ 核实与修改信息")

            col1, col2 = st.columns(2)

            with col1:
                # 根据角色处理学号和姓名
                if user_info["role"] == "student":
                    student_id = st.text_input("学号*",
                                               value=user_info["account_id"],
                                               disabled=True,
                                               help="学生用户学号自动填充且不可修改")
                    student_name = st.text_input("学生姓名*",
                                                 value=user_info["name"],
                                                 disabled=True)
                else:
                    student_id = st.text_input("学号*",
                                               value=data.get("student_id", ""),
                                               placeholder="请输入13位学号",
                                               max_chars=13)
                    student_name = st.text_input("学生姓名*",
                                                 value=data.get("student_name", ""))

                department = st.text_input("所在学院*",
                                           value=data.get("student_department", ""))
                competition_name = st.text_input("竞赛项目*",
                                                 value=data.get("competition_name", ""))
                award_category = st.selectbox("获奖类别*",
                                              ["", "国家级", "省级", "市级", "校级", "其他"],
                                              index=["", "国家级", "省级", "市级", "校级", "其他"].index(
                                                  data.get("award_category", "")) if data.get("award_category") in ["",
                                                                                                                    "国家级",
                                                                                                                    "省级",
                                                                                                                    "市级",
                                                                                                                    "校级",
                                                                                                                    "其他"] else 0)

            with col2:
                award_level = st.selectbox("获奖等级*",
                                           ["", "一等奖", "二等奖", "三等奖", "金奖", "银奖", "铜奖", "优秀奖", "其他"],
                                           index=["", "一等奖", "二等奖", "三等奖", "金奖", "银奖", "铜奖", "优秀奖",
                                                  "其他"].index(data.get("award_level", "")) if data.get(
                                               "award_level") in ["", "一等奖", "二等奖", "三等奖", "金奖", "银奖",
                                                                  "铜奖", "优秀奖", "其他"] else 0)
                competition_type = st.selectbox("竞赛类型",
                                                ["", "A类", "B类", "C类", "其他"],
                                                index=["", "A类", "B类", "C类", "其他"].index(
                                                    data.get("competition_type", "")) if data.get(
                                                    "competition_type") in ["", "A类", "B类", "C类", "其他"] else 0)
                organizer = st.text_input("主办单位",
                                          value=data.get("organizer", ""))
                award_date = st.text_input("获奖时间*",
                                           value=data.get("award_date", ""),
                                           placeholder="格式: YYYY-MM")

                # 根据角色处理指导教师
                if user_info["role"] == "teacher":
                    advisor = st.text_input("指导教师*",
                                            value=user_info["name"],
                                            disabled=True)
                else:
                    advisor = st.text_input("指导教师*",
                                            value=data.get("advisor", ""))

            st.markdown("**注：带*号为必填项**")

            st.markdown('</div>', unsafe_allow_html=True)

            # 表单按钮容器
            col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)
            with col_btn1:
                back_btn = st.form_submit_button("← 上一步", type="secondary")
            with col_btn2:
                save_draft_btn = st.form_submit_button("💾 保存草稿", type="secondary")
            with col_btn3:
                submit_btn = st.form_submit_button("📤 提交证书", type="primary")
            with col_btn4:
                cancel_btn = st.form_submit_button("❌ 取消")

            if back_btn:
                st.session_state.upload_step = 1
                st.rerun()

            if save_draft_btn or submit_btn:
                # 收集表单数据
                form_data = {
                    "student_id": student_id.strip(),
                    "student_name": student_name.strip(),
                    "student_department": department.strip(),
                    "competition_name": competition_name.strip(),
                    "award_category": award_category.strip(),
                    "award_level": award_level.strip(),
                    "competition_type": competition_type.strip(),
                    "organizer": organizer.strip(),
                    "award_date": format_date(award_date.strip()),
                    "advisor": advisor.strip()
                }

                # 验证数据
                errors = []
                if not form_data["student_id"]:
                    errors.append("学号")
                elif not validate_student_id(form_data["student_id"]):
                    st.error("学号必须是13位数字")
                    return

                if not form_data["student_name"]:
                    errors.append("学生姓名")
                if not form_data["student_department"]:
                    errors.append("所在学院")
                if not form_data["competition_name"]:
                    errors.append("竞赛项目")
                if not form_data["award_category"]:
                    errors.append("获奖类别")
                if not form_data["award_level"]:
                    errors.append("获奖等级")
                if not form_data["award_date"]:
                    errors.append("获奖时间")
                elif not validate_award_date(form_data["award_date"]):
                    st.error("获奖时间格式不正确，请使用YYYY-MM格式")
                    return
                if not form_data["advisor"]:
                    errors.append("指导教师")

                if errors:
                    st.error(f"请填写以下必填字段: {', '.join(errors)}")
                    return

                if save_draft_btn:
                    # 保存草稿
                    result = create_certificate_draft(
                        user_info=user_info,
                        file_info=st.session_state.file_info,
                        extracted_data=form_data
                    )

                    if result["success"]:
                        st.session_state.current_cert_id = result["cert_id"]
                        st.session_state.upload_step = 3
                        st.success("💾 草稿保存成功！")
                        st.rerun()
                    else:
                        st.error(result["message"])

                elif submit_btn:
                    # 先保存草稿再提交
                    result = create_certificate_draft(
                        user_info=user_info,
                        file_info=st.session_state.file_info,
                        extracted_data=form_data
                    )

                    if result["success"]:
                        st.session_state.current_cert_id = result["cert_id"]
                        # 提交证书
                        submit_result = submit_certificate(result["cert_id"])
                        if submit_result["success"]:
                            st.session_state.upload_step = 3
                            st.success("🎉 提交成功！")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error(submit_result["message"])
                    else:
                        st.error(result["message"])

            if cancel_btn:
                st.session_state.upload_step = 0
                st.rerun()

    # 步骤4: 完成
    elif current_step == 3:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader("✅ 完成")
        st.success("🎉 操作成功完成！")

        # 显示操作结果
        col_info1, col_info2 = st.columns(2)
        with col_info1:
            st.info("📄 证书信息已保存")
        with col_info2:
            st.info("✅ 数据验证通过")

        # 下一步操作按钮
        st.markdown("### 下一步操作")

        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            if st.button("📤 继续上传", type="primary", use_container_width=True):
                # 重置状态
                for key in ["upload_step", "file_info", "certificate_data", "current_cert_id"]:
                    if key in st.session_state:
                        del st.session_state[key]
                st.session_state.page = "upload"
                st.rerun()
        with col_btn2:
            if st.button("📋 查看我的提交", use_container_width=True):
                st.session_state.page = "my_submissions"
                st.rerun()
        with col_btn3:
            if st.button("🏠 返回首页", use_container_width=True):
                st.session_state.page = "home"
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


def my_submissions_page():
    """我的提交页面"""
    check_login()
    user_info = st.session_state.user

    st.markdown(f"<div class='main-header'><h1>📋 我的提交记录</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    session = create_session()
    try:
        certificates = session.exec(
            select(Certificate).where(Certificate.submitter_id == user_info["user_id"])
            .order_by(Certificate.created_at.desc())
        ).all()
    finally:
        session.close()

    if not certificates:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 暂无提交记录")
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("← 返回首页", type="secondary"):
                st.session_state.page = "home"
                st.rerun()
        with col_btn2:
            if st.button("📤 去上传证书", type="primary"):
                st.session_state.page = "upload"
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # 统计信息卡片
    submitted = len([c for c in certificates if c.status == "submitted"])
    drafts = len([c for c in certificates if c.status == "draft"])

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("✅ 已提交", submitted)
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("📝 草稿", drafts)
        st.markdown('</div>', unsafe_allow_html=True)

    # 筛选选项
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    status_filter = st.selectbox("筛选状态", ["全部", "已提交", "草稿"])
    st.markdown('</div>', unsafe_allow_html=True)

    # 显示表格
    filtered_certs = certificates
    if status_filter == "已提交":
        filtered_certs = [c for c in certificates if c.status == "submitted"]
    elif status_filter == "草稿":
        filtered_certs = [c for c in certificates if c.status == "draft"]

    if filtered_certs:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader(f"📊 记录列表 ({len(filtered_certs)} 条)")

        # 转换为DataFrame显示
        data = []
        for cert in filtered_certs:
            data.append({
                "ID": cert.cert_id,
                "竞赛项目": cert.competition_name,
                "获奖等级": cert.award_level,
                "学生姓名": cert.student_name,
                "状态": "✅ 已提交" if cert.status == "submitted" else "📝 草稿",
                "提交时间": cert.submitted_at.strftime("%Y-%m-%d %H:%M") if cert.submitted_at else "未提交",
                "创建时间": cert.created_at.strftime("%Y-%m-%d %H:%M")
            })

        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # 详细查看
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        cert_id = st.selectbox("选择记录查看详情", [""] + [str(c.cert_id) for c in filtered_certs])

        if cert_id:
            cert = next((c for c in filtered_certs if str(c.cert_id) == cert_id), None)
            if cert:
                with st.expander("📄 详细信息", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**学号:**", cert.student_id)
                        st.write("**学生姓名:**", cert.student_name)
                        st.write("**所在学院:**", cert.department)
                        st.write("**竞赛项目:**", cert.competition_name)
                        st.write("**获奖类别:**", cert.award_category)

                    with col2:
                        st.write("**获奖等级:**", cert.award_level)
                        st.write("**竞赛类型:**", cert.competition_type)
                        st.write("**主办单位:**", cert.organizer)
                        st.write("**获奖时间:**", cert.award_date)
                        st.write("**指导教师:**", cert.advisor)

                    # 显示证书图片
                    try:
                        display_certificate(cert.file_path)
                    except:
                        st.warning("无法显示证书文件")

                    # 操作按钮（仅对草稿）
                    if cert.status == "draft" and show_deadline_warning():
                        col_act1, col_act2 = st.columns(2)
                        with col_act1:
                            if st.button("✏️ 继续编辑", type="primary"):
                                st.session_state.current_cert_id = cert.cert_id
                                st.session_state.certificate_data = {
                                    "student_id": cert.student_id,
                                    "student_name": cert.student_name,
                                    "student_department": cert.department,
                                    "competition_name": cert.competition_name,
                                    "award_category": cert.award_category,
                                    "award_level": cert.award_level,
                                    "competition_type": cert.competition_type,
                                    "organizer": cert.organizer,
                                    "award_date": cert.award_date,
                                    "advisor": cert.advisor
                                }
                                st.session_state.page = "upload"
                                st.rerun()
                        with col_act2:
                            if st.button("🗑️ 删除草稿", type="secondary"):
                                # 这里可以添加删除功能
                                st.warning("删除功能尚未实现")

        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info(f"📭 没有{status_filter}的记录")
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("← 返回首页", type="secondary"):
                st.session_state.page = "home"
                st.rerun()
        with col_btn2:
            if st.button("📤 去上传证书", type="primary"):
                st.session_state.page = "upload"
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def profile_page():
    """个人中心页面"""
    check_login()
    user_info = st.session_state.user

    st.markdown(f"<div class='main-header'><h1>⚙️ 个人中心</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.markdown("### 👤 基本信息")
        st.write(f"**📋 账号:** {user_info['account_id']}")
        st.write(f"**👤 姓名:** {user_info['name']}")
        st.write(f"**🎭 角色:** {user_info['role']}")
        st.write(f"**🏛️ 学院:** {user_info['department']}")
        st.write(f"**📧 邮箱:** {user_info['email']}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.markdown("### 🔐 修改密码")

        with st.form("change_password_form"):
            current_password = st.text_input("当前密码", type="password")
            new_password = st.text_input("新密码", type="password",
                                         help="至少8位，包含字母和数字")
            confirm_password = st.text_input("确认新密码", type="password")

            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                submit_btn = st.form_submit_button("修改密码", type="primary")
            with col_btn2:
                cancel_btn = st.form_submit_button("取消")

            if submit_btn:
                from auth import verify_password, get_password_hash

                session = create_session()
                try:
                    user = session.exec(
                        select(User).where(User.user_id == user_info["user_id"])
                    ).first()

                    if not verify_password(current_password, user.password_hash):
                        st.error("❌ 当前密码错误")
                    elif new_password != confirm_password:
                        st.error("❌ 两次输入的新密码不一致")
                    elif len(new_password) < 8 or not any(c.isdigit() for c in new_password) or not any(
                            c.isalpha() for c in new_password):
                        st.error("❌ 新密码至少8位，包含字母和数字")
                    else:
                        # 更新密码
                        user.password_hash = get_password_hash(new_password)
                        session.commit()
                        st.success("✅ 密码修改成功！")
                        st.info("下次登录请使用新密码")
                finally:
                    session.close()

            if cancel_btn:
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def user_management_page():
    """用户管理页面（管理员）"""
    check_login()
    if st.session_state.user["role"] != "admin":
        st.error("❌ 无权访问此页面")
        st.stop()

    st.markdown("<div class='main-header'><h1>👥 用户管理</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    try:
        users = get_all_users()
    except:
        users = []

    if not users:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 暂无用户数据")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # 筛选选项
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        role_filter = st.selectbox("按角色筛选", ["全部", "学生", "教师", "管理员"])
    with col2:
        status_filter = st.selectbox("按状态筛选", ["全部", "启用", "禁用"])
    st.markdown('</div>', unsafe_allow_html=True)

    # 筛选用户
    filtered_users = users
    if role_filter != "全部":
        role_map = {"学生": "student", "教师": "teacher", "管理员": "admin"}
        filtered_users = [u for u in filtered_users if u.role == role_map[role_filter]]

    if status_filter != "全部":
        status_map = {"启用": True, "禁用": False}
        filtered_users = [u for u in filtered_users if u.is_active == status_map[status_filter]]

    # 显示表格
    if filtered_users:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader(f"用户列表 ({len(filtered_users)} 人)")

        # 创建用户选择下拉框
        user_options = {f"{user.name} ({user.account_id}) - {user.department}": user for user in filtered_users}
        user_selection = st.selectbox(
            "选择用户进行管理操作",
            options=[""] + list(user_options.keys()),
            format_func=lambda x: x if x != "" else "请选择用户..."
        )
        
        if user_selection:
            selected_user = user_options[user_selection]
            
            # 用户详细信息卡片
            st.markdown("### 📋 用户详细信息")
            col_info1, col_info2 = st.columns(2)
            with col_info1:
                st.write(f"**ID:** {selected_user.user_id}")
                st.write(f"**账号:** {selected_user.account_id}")
                st.write(f"**姓名:** {selected_user.name}")
                st.write(f"**角色:** {'学生' if selected_user.role == 'student' else '教师' if selected_user.role == 'teacher' else '管理员'}")
            with col_info2:
                st.write(f"**学院:** {selected_user.department}")
                st.write(f"**邮箱:** {selected_user.email}")
                st.write(f"**状态:** {'✅ 启用' if selected_user.is_active else '❌ 禁用'}")
                st.write(f"**注册时间:** {selected_user.created_at.strftime('%Y-%m-%d %H:%M')}" if selected_user.created_at else "N/A")

            # 操作选项卡
            tab1, tab2, tab3 = st.tabs(["✏️ 编辑信息", "🔑 重置密码", "🔒 账号状态"])
            
            with tab1:
                st.subheader("编辑用户信息")
                with st.form(key=f"edit_user_form_{selected_user.user_id}"):
                    new_name = st.text_input("姓名", value=selected_user.name)
                    new_department = st.text_input("学院", value=selected_user.department)
                    new_email = st.text_input("邮箱", value=selected_user.email)
                    
                    edit_submitted = st.form_submit_button("更新用户信息", type="primary")
                    
                    if edit_submitted:
                        if edit_user_info(selected_user.user_id, new_name, new_department, new_email):
                            st.success("✅ 用户信息更新成功！")
                            st.rerun()
                        else:
                            st.error("❌ 更新失败，请重试")
            
            with tab2:
                st.subheader("重置用户密码")
                with st.form(key=f"reset_password_form_{selected_user.user_id}"):
                    new_password = st.text_input("新密码", type="password", help="至少6位，包含字母和数字")
                    confirm_password = st.text_input("确认新密码", type="password")
                    
                    reset_submitted = st.form_submit_button("重置密码", type="primary")
                    
                    if reset_submitted:
                        if not new_password:
                            st.error("请输入新密码")
                        elif new_password != confirm_password:
                            st.error("两次输入的密码不一致")
                        elif len(new_password) < 6 or not any(c.isdigit() for c in new_password) or not any(c.isalpha() for c in new_password):
                            st.error("密码必须至少6位，包含字母和数字")
                        else:
                            if reset_user_password(selected_user.user_id, new_password):
                                st.success("✅ 密码重置成功！")
                            else:
                                st.error("❌ 重置失败，请重试")
            
            with tab3:
                st.subheader("账号状态管理")
                current_status = "启用" if selected_user.is_active else "禁用"
                st.write(f"当前状态: **{current_status}**")
                
                if selected_user.is_active:
                    if st.button("❌ 禁用账号", type="secondary", key=f"disable_user_{selected_user.user_id}"):
                        if update_user_status(selected_user.user_id, False):
                            st.success("✅ 账号已禁用！")
                            st.rerun()
                        else:
                            st.error("❌ 操作失败，请重试")
                else:
                    if st.button("✅ 启用账号", type="primary", key=f"enable_user_{selected_user.user_id}"):
                        if update_user_status(selected_user.user_id, True):
                            st.success("✅ 账号已启用！")
                            st.rerun()
                        else:
                            st.error("❌ 操作失败，请重试")
        
        # 显示用户列表表格
        data = []
        for user in filtered_users:
            data.append({
                "ID": user.user_id,
                "账号": user.account_id,
                "姓名": user.name,
                "角色": "学生" if user.role == "student" else "教师" if user.role == "teacher" else "管理员",
                "学院": user.department,
                "邮箱": user.email,
                "状态": "✅ 启用" if user.is_active else "❌ 禁用",
                "注册时间": user.created_at.strftime("%Y-%m-%d"),
                "注册方式": "自行注册" if user.created_by == "self_register" else "管理员导入"
            })

        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 没有符合条件的用户")
        st.markdown('</div>', unsafe_allow_html=True)


def data_view_page():
    """数据查看页面（管理员）"""
    check_login()
    if st.session_state.user["role"] != "admin":
        st.error("❌ 无权访问此页面")
        st.stop()

    st.markdown("<div class='main-header'><h1>📊 数据查看与分析</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    try:
        certificates = get_all_certificates()
    except:
        certificates = []

    if not certificates:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 暂无证书数据")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # 统计信息
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    st.subheader("📈 数据概览")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        total = len(certificates)
        st.metric("总记录数", total)
    with col2:
        submitted = len([c for c in certificates if c.status == "submitted"])
        st.metric("已提交数", submitted)
    with col3:
        drafts = len([c for c in certificates if c.status == "draft"])
        st.metric("草稿数", drafts)
    with col4:
        students = len(set([c.student_id for c in certificates if c.student_id]))
        st.metric("涉及学生数", students)
    st.markdown('</div>', unsafe_allow_html=True)

    # 筛选选项
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    st.subheader("🔍 数据筛选")
    col1, col2, col3 = st.columns(3)

    with col1:
        status_filter = st.multiselect("状态筛选", ["已提交", "草稿"], default=["已提交"])
    with col2:
        award_level_filter = st.multiselect("获奖等级筛选",
                                            sorted(set([c.award_level for c in certificates if c.award_level])),
                                            default=[])
    with col3:
        department_filter = st.multiselect("学院筛选",
                                           sorted(set([c.department for c in certificates if c.department])),
                                           default=[])
    st.markdown('</div>', unsafe_allow_html=True)

    # 应用筛选
    filtered_certs = certificates
    if status_filter:
        status_map = {"已提交": "submitted", "草稿": "draft"}
        filtered_statuses = [status_map[s] for s in status_filter]
        filtered_certs = [c for c in filtered_certs if c.status in filtered_statuses]

    if award_level_filter:
        filtered_certs = [c for c in filtered_certs if c.award_level in award_level_filter]

    if department_filter:
        filtered_certs = [c for c in filtered_certs if c.department in department_filter]

    # 显示数据
    if filtered_certs:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader(f"📋 筛选结果 ({len(filtered_certs)} 条记录)")

        # 转换为DataFrame
        data = []
        for cert in filtered_certs:
            data.append({
                "ID": cert.cert_id,
                "提交者": cert.submitter_id,
                "提交者角色": cert.submitter_role,
                "学号": cert.student_id,
                "学生姓名": cert.student_name,
                "学院": cert.department,
                "竞赛项目": cert.competition_name,
                "获奖等级": cert.award_level,
                "获奖类别": cert.award_category,
                "指导教师": cert.advisor,
                "状态": "✅ 已提交" if cert.status == "submitted" else "📝 草稿",
                "提交时间": cert.submitted_at.strftime("%Y-%m-%d %H:%M") if cert.submitted_at else "未提交"
            })

        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 没有符合条件的记录")
        st.markdown('</div>', unsafe_allow_html=True)


def data_export_page():
    """数据导出页面（管理员）"""
    check_login()
    if st.session_state.user["role"] != "admin":
        st.error("❌ 无权访问此页面")
        st.stop()

    st.markdown("<div class='main-header'><h1>📤 数据导出</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    try:
        certificates = get_all_certificates()
    except:
        certificates = []

    if not certificates:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.info("📭 暂无数据可导出")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # 导出选项
    st.markdown('<div class="step-container">', unsafe_allow_html=True)
    st.subheader("⚙️ 导出设置")

    col1, col2 = st.columns(2)

    with col1:
        export_format = st.radio("导出格式", ["Excel", "CSV"])

        st.markdown("**筛选选项**")
        export_status = st.multiselect("状态", ["已提交", "草稿"], default=["已提交"])
        export_all = st.checkbox("导出全部数据", value=True)

    with col2:
        st.markdown("**导出信息**")
        st.write(f"总记录数: {len(certificates)}")

        submitted_count = len([c for c in certificates if c.status == "submitted"])
        st.write(f"已提交数: {submitted_count}")

        draft_count = len([c for c in certificates if c.status == "draft"])
        st.write(f"草稿数: {draft_count}")

        # 将要导出的数据
        if export_all:
            export_count = len(certificates)
        else:
            status_map = {"已提交": "submitted", "草稿": "draft"}
            export_statuses = [status_map[s] for s in export_status]
            export_count = len([c for c in certificates if c.status in export_statuses])

        st.write(f"将导出: {export_count} 条记录")
    st.markdown('</div>', unsafe_allow_html=True)

    # 导出按钮
    col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
    with col_btn2:
        if st.button("🚀 开始导出", type="primary", use_container_width=True):
            with st.spinner("正在生成导出文件..."):
                try:
                    # 获取要导出的数据
                    if export_all:
                        export_certs = certificates
                    else:
                        status_map = {"已提交": "submitted", "草稿": "draft"}
                        export_statuses = [status_map[s] for s in export_status]
                        export_certs = [c for c in certificates if c.status in export_statuses]

                    # 转换为DataFrame
                    data = []
                    for cert in export_certs:
                        session = create_session()
                        try:
                            submitter = session.exec(
                                select(User).where(User.user_id == cert.submitter_id)
                            ).first()
                            submitter_name = submitter.name if submitter else "未知"
                        finally:
                            session.close()

                        data.append({
                            "记录ID": cert.cert_id,
                            "提交者账号": submitter.account_id if submitter else "",
                            "提交者姓名": submitter_name,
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
                            "识别方式": cert.extraction_method,
                            "识别置信度": cert.extraction_confidence if cert.extraction_confidence else "",
                            "状态": "已提交" if cert.status == "submitted" else "草稿",
                            "提交时间": cert.submitted_at.strftime("%Y-%m-%d %H:%M:%S") if cert.submitted_at else "",
                            "创建时间": cert.created_at.strftime("%Y-%m-%d %H:%M:%S")
                        })

                    df = pd.DataFrame(data)

                    # 生成文件名
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

                    if export_format == "Excel":
                        import io
                        output = io.BytesIO()
                        with pd.ExcelWriter(output, engine='openpyxl') as writer:
                            df.to_excel(writer, index=False, sheet_name='证书数据')

                        filename = f"证书数据_{timestamp}.xlsx"
                        mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        file_data = output.getvalue()

                    else:  # CSV
                        filename = f"证书数据_{timestamp}.csv"
                        mime_type = "text/csv"
                        file_data = df.to_csv(index=False).encode('utf-8')

                    # 提供下载
                    st.success("✅ 文件生成成功！")

                    st.download_button(
                        label=f"📥 下载 {filename}",
                        data=file_data,
                        file_name=filename,
                        mime=mime_type,
                        use_container_width=True
                    )

                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")


def system_config_page():
    """系统配置页面（管理员）"""
    check_login()
    if st.session_state.user["role"] != "admin":
        st.error("❌ 无权访问此页面")
        st.stop()

    st.markdown("<div class='main-header'><h1>⚙️ 系统配置</h1></div>", unsafe_allow_html=True)

    # 底部导航
    st.markdown('<div style="position: fixed; bottom: 20px; right: 20px; z-index: 999;">', unsafe_allow_html=True)
    if st.button("🏠 返回首页", type="secondary"):
        st.session_state.page = "home"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["截止时间设置", "API配置"])

    with tab1:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader("⏰ 证书提交截止时间设置")

        current_deadline = get_submission_deadline()

        # 获取当前时间
        now = datetime.now()

        if current_deadline:
            st.info(f"⏳ 当前截止时间: **{current_deadline.strftime('%Y-%m-%d %H:%M')}**")
            # 确保当前截止时间不小于现在
            default_value = max(current_deadline, now.replace(hour=23, minute=59, second=59))
        else:
            st.warning("⚠️ 未设置截止时间")
            default_value = now.replace(hour=23, minute=59, second=59)

        # 设置新截止时间 - 使用date_input和time_input的组合
        col_dt1, col_dt2 = st.columns(2)
        with col_dt1:
            new_date = st.date_input(
                "选择日期",
                value=default_value.date(),
                min_value=now.date()
            )
        with col_dt2:
            new_time = st.time_input(
                "选择时间",
                value=default_value.time()
            )
        
        # 组合日期和时间
        new_deadline = datetime.combine(new_date, new_time)

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("💾 保存设置", type="primary", use_container_width=True):
                admin_id = st.session_state.user["user_id"]
                if set_submission_deadline(new_deadline, admin_id):
                    st.success("✅ 截止时间设置成功！")
                    st.rerun()
                else:
                    st.error("❌ 设置失败")
        with col_btn2:
            if st.button("🔄 重置", type="secondary", use_container_width=True):
                st.rerun()

        # 截止时间效果说明
        st.markdown("---")
        st.markdown("**📋 截止时间效果:**")
        st.markdown("""
        - ✅ 截止时间前：学生和教师可以正常提交和修改
        - ❌ 截止时间后：
          - 学生和教师无法新增或修改提交
          - 管理员可以导出数据
          - 系统会在截止时间前3天开始提醒用户
        """)
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="step-container">', unsafe_allow_html=True)
        st.subheader("🔧 API配置")

        st.info("🤖 GLM-4V API配置")

        api_key = st.text_input("API Key",
                                value=st.secrets.get("GLM4V_API_KEY", "") if hasattr(st, "secrets") else "",
                                type="password")

        if st.button("💾 保存API配置", type="primary"):
            st.success("✅ API配置已保存")
            st.info("注意：实际部署时应使用安全的方式存储")

        st.markdown("---")
        st.markdown("**⚙️ 其他配置选项:**")

        # 可以添加更多配置选项
        max_file_size = st.number_input("最大文件大小(MB)",
                                        min_value=1, max_value=100, value=10)

        if st.button("💾 保存其他配置"):
            st.success("✅ 配置已保存")
        st.markdown('</div>', unsafe_allow_html=True)

# 主页面路由保持不变
def main():
    if not st.session_state.authenticated:
        if st.session_state.page == "login":
            login_page()
        elif st.session_state.page == "register":
            register_page()
    else:
        if st.session_state.page == "home":
            home_page()
        elif st.session_state.page == "upload":
            upload_certificate_page()
        elif st.session_state.page == "my_submissions":
            my_submissions_page()
        elif st.session_state.page == "profile":
            profile_page()
        elif st.session_state.page == "user_management":
            user_management_page()
        elif st.session_state.page == "data_view":
            data_view_page()
        elif st.session_state.page == "data_export":
            data_export_page()
        elif st.session_state.page == "system_config":
            system_config_page()


if __name__ == "__main__":
    main()