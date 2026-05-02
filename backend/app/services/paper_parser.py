"""
从generate_files.py移植的试卷解析逻辑
负责从HTML文件中提取题目和英语大题
"""

import re
from pathlib import Path
from html import unescape


def read_html_file(file_path):
    """读取HTML文件，自动检测编码（支持UTF-8和GBK）"""
    with open(file_path, 'rb') as f:
        raw = f.read()
    try:
        return raw.decode('utf-8'), 'utf-8'
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode('gbk'), 'gbk'
    except UnicodeDecodeError:
        return raw.decode('gb18030', errors='replace'), 'gb18030'


def decode_html_bytes(html_bytes):
    """解码HTML字节流，自动检测编码"""
    try:
        return html_bytes.decode('utf-8')
    except UnicodeDecodeError:
        try:
            return html_bytes.decode('gbk')
        except UnicodeDecodeError:
            return html_bytes.decode('gb18030', errors='replace')


def extract_year(filename):
    """从文件名提取年份"""
    match = re.search(r'(\d{4})年', filename)
    return match.group(1) if match else '其他'


def extract_questions(html_content, html_file, subject_folder=None):
    """从HTML内容提取题目，保留图片"""
    questions = []

    if isinstance(html_content, bytes):
        content = decode_html_bytes(html_content)
    else:
        content = html_content

    content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)

    img_pattern = re.compile(r'<img[^>]*src=["\']([^"\']+)["\'][^>]*>', re.IGNORECASE)
    img_data = []
    for match in img_pattern.finditer(content):
        img_data.append((match.start(), match.group(0), match.group(1)))

    processed = content
    q_positions = []

    html_q_pattern = re.compile(
        r'<span[^>]*>\s*(\d{1,2})\s*[\.．。、]\s*</span>',
        re.IGNORECASE
    )

    for match in html_q_pattern.finditer(processed):
        q_num = int(match.group(1))
        if q_num <= 50:
            q_positions.append((q_num, match.start(), match.end()))

    text_q_pattern = re.compile(r'(?:^|\n|\s)(\d{1,2})\s*[\.．。、]\s+')
    for match in text_q_pattern.finditer(processed):
        q_num = int(match.group(1))
        if q_num <= 50 and q_num not in [p[0] for p in q_positions]:
            pos = match.start()
            if pos > 0:
                char_before = processed[pos-1] if pos < len(processed) else ''
                if char_before.isalpha():
                    continue
            q_positions.append((q_num, match.start(), match.end()))

    q_positions.sort(key=lambda x: x[1])

    found_questions = set()

    for i, (q_num, start, end) in enumerate(q_positions):
        if q_num in found_questions:
            continue

        if i + 1 < len(q_positions):
            next_start = q_positions[i + 1][1]
            q_html = processed[start:next_start]
        else:
            remaining = processed[start:]
            end_markers = ['答案', '参考答案', '【答案】', '解答：', '解析：']
            min_pos = len(remaining)
            for marker in end_markers:
                pos = remaining.find(marker)
                if pos > 50 and pos < min_pos:
                    min_pos = pos
            q_html = remaining[:min_pos]

        q_html_clean = re.sub(r'</?span[^>]*>', '', q_html)
        q_html_clean = re.sub(r'<p[^>]*>', '<p>', q_html_clean)
        q_html_clean = re.sub(r'</p>', '</p><br>', q_html_clean)
        q_html_clean = re.sub(r'<div[^>]*>', '<div>', q_html_clean)
        q_html_clean = re.sub(r'</div>', '', q_html_clean)
        q_html_clean = re.sub(r'style=["\'][^"\']*["\']', '', q_html_clean)
        q_html_clean = re.sub(r'class=["\'][^"\']*["\']', '', q_html_clean)

        def fix_img_src(m):
            src = m.group(1)
            if subject_folder and not src.startswith(('http://', 'https://', '/data/', '../')):
                src = f'/data/{subject_folder}/{src}'
            return f'<img src="{src}" style="max-width:100%;height:auto;">'

        q_html_clean = img_pattern.sub(fix_img_src, q_html_clean)

        q_text = re.sub(r'<img[^>]*>', '[图片]', q_html_clean)
        q_text = re.sub(r'<[^>]+>', ' ', q_text)
        q_text = unescape(q_text)
        q_text = re.sub(r'\s+', ' ', q_text).strip()

        if len(q_text) < 10:
            continue

        if q_text.startswith(':') or q_text.startswith("gn:") or q_text.startswith("le'>"):
            continue

        skip_keywords = [
            '答题前', '注意事项', '考生务必', '考生必须', '答题卡',
            '本试卷共', '考试用时', '可能用到的相对原子质量',
            '铅笔把', '黑色字迹', '涂改液', '圆珠笔', '条形码',
            '本卷分', '满分为', '考试时间', '共页', '选择题', '非选择题'
        ]
        if any(kw in q_text for kw in skip_keywords):
            continue

        found_questions.add(q_num)
        questions.append({
            'num': q_num,
            'text': q_text,
            'html': q_html_clean,
            'file': html_file,
        })

    questions.sort(key=lambda x: x['num'])
    return questions


def extract_english_questions(html_content, html_file, subject_folder=None):
    """从英语HTML内容提取大题分类信息"""
    from ..config import ENGLISH_SECTIONS

    sections = []

    if isinstance(html_content, bytes):
        content = decode_html_bytes(html_content)
    else:
        content = html_content

    clean_content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
    clean_content = re.sub(r'<script[^>]*>.*?</script>', '', clean_content, flags=re.DOTALL | re.IGNORECASE)

    text_only = re.sub(r'<[^>]+>', ' ', clean_content)
    text_only = re.sub(r'\s+', ' ', text_only)

    section_pattern = re.compile(
        r'([一二三四五六七八九十]+)[、．.]\s*([^\s，。；（]+(?:选择|填空|阅读|写作|表达|作文))',
        re.IGNORECASE
    )

    text_positions = []
    for match in section_pattern.finditer(text_only):
        section_num = match.group(1)
        section_name = match.group(2).strip()
        text_positions.append({
            'num': section_num,
            'name': f"{section_num}、{section_name}",
            'start': match.start(),
            'end': match.end()
        })

    if not text_positions:
        return sections

    html_section_pattern = re.compile(
        r'([一二三四五六七八九十]+)[、．.]\s*[^\s<，。；]*(?:选择|填空|阅读|写作|表达|作文)',
        re.IGNORECASE
    )

    html_positions = []
    for match in html_section_pattern.finditer(clean_content):
        title_text = match.group(0)
        num_match = re.match(r'([一二三四五六七八九十]+)', title_text)
        if num_match:
            html_positions.append({
                'start': match.start(),
                'end': match.end(),
                'title': title_text
            })

    for i, pos in enumerate(html_positions):
        start = pos['start']
        if i + 1 < len(html_positions):
            end = html_positions[i + 1]['start']
        else:
            end = len(clean_content)

        section_html = clean_content[start:end]

        section_html = re.sub(r'style=["\'][^"\']*["\']', '', section_html)
        section_html = re.sub(r'class=["\'][^"\']*["\']', '', section_html)
        img_pattern = re.compile(r'<img[^>]*src=["\']([^"\']+)["\'][^>]*>', re.IGNORECASE)

        def fix_img_src(m):
            src = m.group(1)
            if subject_folder and not src.startswith(('http://', 'https://', '/data/', '../')):
                src = f'/data/{subject_folder}/{src}'
            return f'<img src="{src}" style="max-width:100%;height:auto;">'

        section_html = img_pattern.sub(fix_img_src, section_html)

        section_type = '其他'
        for stype, keywords in ENGLISH_SECTIONS.items():
            if any(kw in pos['title'] for kw in keywords):
                section_type = stype
                break

        section_text = re.sub(r'<[^>]+>', ' ', section_html)
        section_text = section_text.replace('&nbsp;', ' ')
        section_text = re.sub(r'\s+', ' ', section_text).strip()

        sections.append({
            'type': section_type,
            'name': pos['title'],
            'text': section_text,
            'file': html_file,
            'secIdx': i + 1
        })

    return sections
