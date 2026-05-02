"""
学科相关API
"""

import re
from collections import Counter
from fastapi import APIRouter, HTTPException
from ..database import get_connection
from ..models import SubjectOut

router = APIRouter(tags=["subjects"])

# 停用词列表
STOPWORDS = {
    # 常见虚词和功能词
    '下列', '关于', '说法', '正确', '错误', '以下', '其中', '属于', '不属于',
    '一种', '这个', '那个', '我们', '他们', '什么', '如何', '为什么', '哪些',
    '可以', '不能', '不会', '题目', '选项', '图片', '如图', '所示', '已知',
    '求证', '证明', '解答', '计算', '简答', '说明', '分析', '比较', '列举',
    '指出', '概述', '概括', '归纳', '总结', '判断', '选择', '填空',
    '的是', '的是', '正确的是', '不正确的是', '说法正确', '说法不正确',
    '下列说法', '下列关于', '下列属于', '下列不属于', '下列有关',
    '填标号', '填化学式', '填字母', '填名称', '写出', '请用',
    '实验目的', '查阅资料', '装置', '步骤', '现象', '结论',
    # 数字和标点
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',
}


@router.get("/subjects", response_model=list[SubjectOut])
async def get_subjects():
    """获取所有学科列表及统计信息"""
    conn = get_connection()
    try:
        subjects = conn.execute('SELECT * FROM subjects ORDER BY id').fetchall()

        result = []
        for subj in subjects:
            # 统计试卷数和题目数
            paper_count = conn.execute(
                'SELECT COUNT(*) FROM papers WHERE subject_id = ?',
                (subj['id'],)
            ).fetchone()[0]

            if subj['is_english']:
                question_count = conn.execute(
                    'SELECT COUNT(*) FROM english_sections WHERE subject_id = ?',
                    (subj['id'],)
                ).fetchone()[0]
            elif subj['skip_questions']:
                question_count = 0
            else:
                question_count = conn.execute(
                    'SELECT COUNT(*) FROM questions WHERE subject_id = ?',
                    (subj['id'],)
                ).fetchone()[0]

            result.append(SubjectOut(
                id=subj['id'],
                name=subj['name'],
                folder=subj['folder'],
                color=subj['color'],
                icon=subj['icon'],
                gradient=subj['gradient'],
                is_english=subj['is_english'],
                skip_questions=subj['skip_questions'],
                paper_count=paper_count,
                question_count=question_count,
            ))

        return result
    finally:
        conn.close()


@router.get("/subjects/{subject_id}", response_model=SubjectOut)
async def get_subject(subject_id: int):
    """获取单个学科详情"""
    conn = get_connection()
    try:
        subj = conn.execute('SELECT * FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        paper_count = conn.execute(
            'SELECT COUNT(*) FROM papers WHERE subject_id = ?',
            (subject_id,)
        ).fetchone()[0]

        if subj['is_english']:
            question_count = conn.execute(
                'SELECT COUNT(*) FROM english_sections WHERE subject_id = ?',
                (subject_id,)
            ).fetchone()[0]
        elif subj['skip_questions']:
            question_count = 0
        else:
            question_count = conn.execute(
                'SELECT COUNT(*) FROM questions WHERE subject_id = ?',
                (subject_id,)
            ).fetchone()[0]

        return SubjectOut(
            id=subj['id'],
            name=subj['name'],
            folder=subj['folder'],
            color=subj['color'],
            icon=subj['icon'],
            gradient=subj['gradient'],
            is_english=subj['is_english'],
            skip_questions=subj['skip_questions'],
            paper_count=paper_count,
            question_count=question_count,
        )
    finally:
        conn.close()


@router.get("/subjects/{subject_id}/topics")
async def get_subject_topics(subject_id: int, limit: int = 20):
    """获取学科的知识点主题列表"""
    conn = get_connection()
    try:
        # 验证学科存在
        subj = conn.execute('SELECT name FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        subject_name = subj['name']

        # 各学科的预设知识点主题
        preset_topics = {
            '化学': [
                '化学方程式', '物质分类', '酸碱盐', '氧化还原反应', '金属活动性',
                '溶液浓度', '化学实验', '空气与氧气', '碳和碳的氧化物', '燃烧与灭火',
                '化学式计算', '质量守恒定律', '化学反应类型', '离子反应', '电解质',
                '有机化学', '化学平衡', '电化学', '元素周期表', '化学键',
            ],
            '物理': [
                '力学', '电学', '光学', '热学', '声学', '牛顿运动定律',
                '压强', '浮力', '电路分析', '欧姆定律', '电功率', '磁现象',
                '电磁感应', '能量守恒', '功和能', '简单机械', '透镜成像',
                '物态变化', '电流电压', '电阻',
            ],
            '数学': [
                '代数运算', '方程与不等式', '函数', '几何证明', '三角形',
                '四边形', '圆', '概率与统计', '一次函数', '二次函数',
                '相似三角形', '全等三角形', '勾股定理', '平面直角坐标系',
                '数据的分析', '整式运算', '分式', '根式', '对数',
            ],
            '语文': [
                '文言文阅读', '现代文阅读', '诗词鉴赏', '作文', '修辞手法',
                '病句修改', '词语运用', '文学常识', '名著阅读', '语言表达',
                '议论文', '记叙文', '说明文', '古诗词默写', '成语运用',
            ],
            '英语': [
                '语法选择', '完形填空', '阅读理解', '书面表达', '词汇运用',
                '时态语态', '从句', '非谓语动词', '虚拟语气', '倒装句',
                '定语从句', '名词性从句', '状语从句', '主谓一致',
            ],
            '历史': [
                '中国古代史', '中国近代史', '中国现代史', '世界古代史',
                '世界近代史', '世界现代史', '改革开放', '抗日战争',
                '辛亥革命', '五四运动', '新中国成立', '工业革命',
                '法国大革命', '美国独立战争', '冷战',
            ],
            '政治': [
                '宪法', '公民权利与义务', '国家机构', '依法治国',
                '社会主义核心价值观', '经济制度', '文化建设', '生态文明',
                '民主政治', '国际关系', '和平与发展', '民族团结',
            ],
        }

        # 返回该学科的预设主题
        topics = preset_topics.get(subject_name, [])
        return topics[:limit]

    finally:
        conn.close()
