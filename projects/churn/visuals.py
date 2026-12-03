"""Small dependency-free SVG views over aggregate output, not customer records."""
from xml.etree.ElementTree import Element, SubElement, tostring


def _element(parent, tag, text=None, **attributes):
    node = SubElement(parent, tag, {key.replace('_', '-'): str(value) for key, value in attributes.items()})
    if text is not None:
        node.text = str(text)
    return node


def bar_svg(rows, label_key, value_key, title):
    root = Element('svg', {'xmlns': 'http://www.w3.org/2000/svg',
                           'viewBox': f'0 0 620 {len(rows) * 38 + 50}',
                           'role': 'img', 'aria-label': title})
    _element(root, 'rect', x=0, y=0, width=620, height=len(rows) * 38 + 50, fill='#fffdf7')
    _element(root, 'text', title, x=8, y=22, font_size=14, fill='#192c32')
    for index, row in enumerate(rows):
        y = 40 + index * 38
        width = max(0, float(row[value_key])) * 4.5
        _element(root, 'text', row[label_key], x=8, y=y + 16, font_size=11, fill='#192c32')
        _element(root, 'rect', x=225, y=y, width=width, height=23, fill='#167e83')
        _element(root, 'text', f'{row[value_key]:.1f}%', x=230 + width, y=y + 16, font_size=11, fill='#192c32')
    return tostring(root, encoding='unicode')


def confusion_svg(matrix):
    root = Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'viewBox': '0 0 460 290',
                           'role': 'img', 'aria-label': 'Frozen test confusion matrix'})
    _element(root, 'rect', x=0, y=0, width=460, height=290, fill='#fffdf7')
    for index, label in enumerate(['Predicted No', 'Predicted Yes']):
        _element(root, 'text', label, x=150 + index * 140, y=30, font_size=13, fill='#192c32')
    for i, label in enumerate(['Actual No', 'Actual Yes']):
        _element(root, 'text', label, x=25, y=105 + i * 100, font_size=13, fill='#192c32')
        for j in range(2):
            _element(root, 'rect', x=140 + j * 140, y=50 + i * 100, width=135, height=95,
                     fill='#d9ecea' if i == j else '#f7dfb7')
            _element(root, 'text', matrix[i][j], x=205 + j * 140, y=105 + i * 100,
                     text_anchor='middle', font_size=22, fill='#192c32')
    _element(root, 'text', 'Actual rows; predicted columns. Positive class = Churn Yes.', x=20, y=275,
             font_size=11, fill='#192c32')
    return tostring(root, encoding='unicode')
