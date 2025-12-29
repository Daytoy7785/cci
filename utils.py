import streamlit as st
from datetime import datetime
from typing import Optional


def show_deadline_warning():
    """显示截止时间警告"""
    from admin_functions import get_submission_deadline

    deadline = get_submission_deadline()
    if deadline:
        now = datetime.now()
        if now > deadline:
            st.error("⚠️ 提交已截止，无法新增或修改提交")
            return False
        elif (deadline - now).days <= 3:
            st.warning(f"⚠️ 提交截止时间: {deadline.strftime('%Y-%m-%d %H:%M')}，请尽快提交")
        else:
            st.info(f"📅 提交截止时间: {deadline.strftime('%Y-%m-%d %H:%M')}")
    return True


def format_date(date_str: str) -> str:
    """格式化日期字符串"""
    try:
        if "-" in date_str:
            parts = date_str.split("-")
            if len(parts) >= 2:
                year = parts[0]
                month = parts[1].zfill(2)
                return f"{year}-{month}"
        return date_str
    except:
        return date_str


def validate_student_id(student_id: str) -> bool:
    """验证学号格式"""
    return len(student_id) == 13 and student_id.isdigit()


def validate_award_date(award_date: str) -> bool:
    """验证获奖时间格式"""
    try:
        if "-" not in award_date:
            return False
        year, month = award_date.split("-")
        if len(year) != 4 or not year.isdigit():
            return False
        if len(month) != 2 or not month.isdigit():
            return False
        month_int = int(month)
        if month_int < 1 or month_int > 12:
            return False
        return True
    except:
        return False