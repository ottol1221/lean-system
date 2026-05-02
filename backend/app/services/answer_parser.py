"""
从generate_files.py移植的答案解析逻辑
负责从答案HTML文件中提取答案和添加锚点
"""

import re
from pathlib import Path
from .paper_parser import read_html_file


def add_anchors_to_answer_files(data_dir, answer_dir_name):
    """给答案HTML文件中的题号添加锚点"""
    answer_path = data_dir / answer_dir_name
    if not answer_path.exists():
        print(f"  答案文件夹不存在: {answer_path}")
        return 0

    skip_keywords = [
        '答题前', '考生务必', '考生必须', '答题卡',
        '本试卷共', '考试用时', '铅笔把', '黑色字迹',
        '涂改液', '圆珠笔', '条形码', '本卷分',
        '满分为', '考试时间', '共页',
    ]

    count = 0
    span_pattern = re.compile(
        r'(<span[^>]*>)(\s*)(\d{1,2})(\s*[\.．。、]\s*)(</span>)',
        re.IGNORECASE
    )

    text_pattern_precise = re.compile(
        r'(<p[^>]*>[\s&nbsp;]*)(\d{1,2})(\s*[\.．。、])',
        re.IGNORECASE
    )

    old_anchor_pattern = re.compile(r'<a\s+id=["\']?q\d{1,2}["\']?\s*>\s*</a>', re.IGNORECASE)

    def _check_skip_area(content, match, question_start):
        after_raw = content[match.end():match.end() + 300]
        after_text = re.sub(r'<[^>]+>', '', after_raw)
        if any(kw in after_text for kw in skip_keywords):
            return True
        before_raw = content[max(0, match.start() - 500):match.start()]
        before_text = re.sub(r'<[^>]+>', '', before_raw)
        if '注意事项' in before_text and question_start > 0 and match.start() < question_start + 200:
            return True
        if match.start() < question_start:
            return True
        return False

    for html_file in answer_path.glob('*.html'):
        try:
            content, encoding_used = read_html_file(html_file)
            original = content

            content = old_anchor_pattern.sub('', content)

            question_start = 0
            for marker in ['一、选择题', '一、单项选择', '一、选择', '第I卷', '第Ⅰ卷',
                           '一．选择题', '一．单项选择', '一、填空', '二、', '二．']:
                pos = content.find(marker)
                if pos > 0 and (question_start == 0 or pos < question_start):
                    question_start = pos
            if question_start == 0:
                ans_pos = content.find('【答案】')
                if ans_pos > 0:
                    question_start = max(0, ans_pos - 5000)

            insertions = []
            inserted_nums = set()

            for match in span_pattern.finditer(content):
                num = match.group(3)
                if int(num) > 50:
                    continue
                if num in inserted_nums:
                    continue
                if _check_skip_area(content, match, question_start):
                    continue
                inserted_nums.add(num)
                insertions.append((match.start(), num, 'span', match.groups()))

            for match in text_pattern_precise.finditer(content):
                num = match.group(2)
                if int(num) > 50:
                    continue
                if num in inserted_nums:
                    continue
                if _check_skip_area(content, match, question_start):
                    continue
                inserted_nums.add(num)
                insertions.append((match.start(), num, 'text', match.groups()))

            insertions.sort(key=lambda x: x[0])
            for pos, num, kind, groups in reversed(insertions):
                anchor = f'<a id="q{num}"></a>'
                if kind == 'span':
                    insert_pos = pos + len(groups[0])
                else:
                    insert_pos = pos + len(groups[0])
                content = content[:insert_pos] + anchor + content[insert_pos:]

            if content != original:
                with open(html_file, 'w', encoding=encoding_used) as f:
                    f.write(content)
                count += 1

        except Exception as e:
            print(f"  处理 {html_file.name} 出错: {e}")

    return count


def add_section_anchors_to_english_answers(data_dir, answer_dir_name):
    """给英语答案HTML文件添加大题锚点"""
    answer_path = data_dir / answer_dir_name
    if not answer_path.exists():
        return 0

    count = 0
    section_pattern = re.compile(
        r'([一二三四五六七八九十]+[、．.]\s*[^\s<；（]+(?:选择|填空|阅读|写作|表达|作文))',
        re.IGNORECASE
    )

    for html_file in answer_path.glob('*.html'):
        en_folder = data_dir / '英语'
        if not (en_folder / html_file.name).exists():
            continue

        try:
            content, encoding_used = read_html_file(html_file)

            if 'id="sec1"' in content:
                continue

            original = content
            matches = list(section_pattern.finditer(content))
            for match in reversed(matches):
                sec_idx = len(matches) - matches.index(match)
                anchor = f'<a id="sec{sec_idx}"></a>'
                content = content[:match.start()] + anchor + content[match.start():]

            if content != original:
                with open(html_file, 'w', encoding=encoding_used) as f:
                    f.write(content)
                count += 1

        except Exception as e:
            pass

    return count


def extract_answers_from_file(answer_file_path, answer_file_name, answer_dir_name):
    """从答案HTML文件中提取所有题目的答案"""
    results = {}

    try:
        content, _ = read_html_file(answer_file_path)

        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)

        q_positions = []
        anchor_pattern = re.compile(r'<a\s+id=["\']?q(\d{1,2})["\']?\s*>\s*</a>')
        for match in anchor_pattern.finditer(content):
            q_num = int(match.group(1))
            if q_num <= 50:
                q_positions.append((q_num, match.start(), match.end()))

        q_positions.sort(key=lambda x: x[1])

        answer_files_dir = Path(answer_file_name).stem + '.files'

        def fix_img_path(img_tag):
            src_match = re.search(r'src=["\']([^"\']+)["\']', img_tag)
            if src_match:
                src = src_match.group(1)
                if not src.startswith(('http://', 'https://', '../', '/')):
                    new_src = f'/data/{answer_dir_name}/{answer_files_dir}/{Path(src).name}'
                else:
                    new_src = src
                img_tag = img_tag.replace(src_match.group(1), new_src)
            if 'style=' not in img_tag:
                img_tag = img_tag.replace('<img', '<img style="max-width:100%;height:auto;"')
            return img_tag

        for i, (q_num, start, end) in enumerate(q_positions):
            if i + 1 < len(q_positions):
                next_start = q_positions[i + 1][1]
                section = content[end:next_start]
            else:
                section = content[end:]

            answer = ''

            answer_start_pattern = re.compile(
                r'<span[^>]*color:[^>]*>【答案】</span>|【答案】',
                re.IGNORECASE
            )
            answer_end_pattern = re.compile(
                r'<span[^>]*color:[^>]*>【解析】</span>|【解析】|<span[^>]*color:[^>]*>【答案】</span>|【答案】',
                re.IGNORECASE
            )

            answer_start_match = answer_start_pattern.search(section)
            if answer_start_match:
                answer_start = answer_start_match.end()
                remaining = section[answer_start:]
                answer_end_match = answer_end_pattern.search(remaining)
                if answer_end_match:
                    answer_section = remaining[:answer_end_match.start()]
                else:
                    answer_section = remaining

                answer_section = answer_section.strip()
                parts = re.split(r'(<img[^>]+>)', answer_section, flags=re.IGNORECASE)
                answer_parts = []
                for part in parts:
                    if part.strip().lower().startswith('<img'):
                        answer_parts.append(fix_img_path(part))
                    else:
                        text = re.sub(r'<[^>]+>', '', part)
                        text = re.sub(r'&nbsp;', ' ', text)
                        text = re.sub(r'\s+', ' ', text).strip()
                        if text and len(text) <= 200:
                            answer_parts.append(text)

                answer = ' '.join(answer_parts)

            if answer:
                results[q_num] = answer

    except Exception as e:
        print(f"  处理 {answer_file_name} 出错: {e}")

    return results


def extract_answer_section_html(answer_file_path, question_num, answer_dir_name):
    """从答案文件中提取指定题号的答案HTML片段"""
    try:
        content, _ = read_html_file(answer_file_path)

        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)

        anchor_pattern = re.compile(r'<a\s+id=["\']?q(\d{1,2})["\']?\s*>\s*</a>')
        q_positions = []
        for match in anchor_pattern.finditer(content):
            q_num = int(match.group(1))
            if q_num <= 50:
                q_positions.append((q_num, match.start(), match.end()))

        q_positions.sort(key=lambda x: x[1])

        for i, (q_num, start, end) in enumerate(q_positions):
            if q_num != question_num:
                continue

            if i + 1 < len(q_positions):
                next_start = q_positions[i + 1][1]
                section = content[end:next_start]
            else:
                section = content[end:]

            # 重写图片路径
            answer_files_dir = Path(answer_file_path).stem + '.files'

            def fix_img_path(m):
                src = m.group(1)
                if not src.startswith(('http://', 'https://', '../', '/')):
                    new_src = f'/data/{answer_dir_name}/{answer_files_dir}/{Path(src).name}'
                else:
                    new_src = src
                return m.group(0).replace(src, new_src)

            img_pattern = re.compile(r'<img[^>]*src=["\']([^"\']+)["\'][^>]*>', re.IGNORECASE)
            section = img_pattern.sub(fix_img_path, section)

            return section.strip()

    except Exception as e:
        pass

    return None
