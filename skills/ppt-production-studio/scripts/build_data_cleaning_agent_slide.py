from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pathlib import Path

# 16:9 one-slide, card-based layout with color system
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])

# palette
BG = RGBColor(243, 247, 255)
TITLE = RGBColor(24, 39, 75)
ACCENT = RGBColor(41, 98, 255)
CARD = RGBColor(255, 255, 255)
CARD_BORDER = RGBColor(206, 220, 245)
TEXT = RGBColor(47, 57, 74)

# background
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = BG

# top ribbon
ribbon = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(0.38))
ribbon.fill.solid(); ribbon.fill.fore_color.rgb = ACCENT
ribbon.line.fill.background()

# title
t = slide.shapes.add_textbox(Inches(0.45), Inches(0.45), Inches(12.5), Inches(0.55)).text_frame
t.text = "数据清洗Agent（Data Cleaning Agent）"
p = t.paragraphs[0]; p.font.size = Pt(30); p.font.bold = True; p.font.color.rgb = TITLE

# subtitle
s = slide.shapes.add_textbox(Inches(0.48), Inches(1.02), Inches(12.2), Inches(0.35)).text_frame
s.text = "核心定位：把资料和工单变成可用知识底座的关键处理模块"
p = s.paragraphs[0]; p.font.size = Pt(13); p.font.bold = True; p.font.color.rgb = ACCENT


def card(x, y, w, h, title, lines, title_bg=None):
    box = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = CARD
    box.line.color.rgb = CARD_BORDER

    if title_bg is None:
        title_bg = RGBColor(232, 239, 255)
    head = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(0.30))
    head.fill.solid(); head.fill.fore_color.rgb = title_bg
    head.line.fill.background()

    tf = slide.shapes.add_textbox(Inches(x+0.12), Inches(y+0.05), Inches(w-0.24), Inches(0.22)).text_frame
    tf.text = title
    p = tf.paragraphs[0]; p.font.size = Pt(11.5); p.font.bold = True; p.font.color.rgb = TITLE

    body = slide.shapes.add_textbox(Inches(x+0.12), Inches(y+0.34), Inches(w-0.24), Inches(h-0.40)).text_frame
    body.clear(); body.word_wrap = True
    for i, ln in enumerate(lines):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text = "• " + ln
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT

card(0.40, 1.45, 4.10, 1.57, "输入来源", [
    "上传资料（PDF文档、图片解析结果）",
    "历史维修工单、维修案例文本",
    "主机厂维修手册、TSB（技术服务公告）",
    "故障码清单、电路图"
])

card(4.65, 1.45, 4.10, 1.57, "核心问题", [
    "文档格式多样（手册/TSB/工单/图片/PDF）",
    "专业术语不一致",
    "数据噪声高",
    "影响后续检索准确性与推理可靠性"
])

card(8.90, 1.45, 4.03, 1.57, "标准化处理流程", [
    "段落切分：非结构化文本→语义完整文本块",
    "术语归一：统一专业术语，消除同义词差异",
    "实体抽取：车型/部件/故障码等关键实体",
    "结构校验→字段对齐→去重纠错"
])

card(0.40, 3.16, 6.22, 2.00, "数据流向与存储", [
    "解析后自动清洗，形成结构化数据源",
    "图数据库：关系型数据（实体关系）",
    "向量数据库：语义向量数据",
    "关系型数据库：按知识树层级存储，支持层级查询"
], title_bg=RGBColor(226, 245, 255))

card(6.76, 3.16, 6.17, 2.00, "输出成果", [
    "可索引文本块：标准化语义单元",
    "结构化字段：提取的关键信息字段",
    "质量评分（Data Quality Score）：量化评估"
], title_bg=RGBColor(226, 245, 255))

card(0.40, 5.30, 6.22, 1.70, "核心价值", [
    "降低数据噪声，减少误检索与错匹配",
    "确保后续推理/检索使用干净数据块",
    "为知识引擎提供高质量可用数据"
], title_bg=RGBColor(233, 255, 236))

card(6.76, 5.30, 6.17, 1.70, "功能架构", [
    "采用子代理处理模式，专项子代理分工清洗",
    "结果汇总返回主代理",
    "支撑标注Agent与检索/推理链路"
], title_bg=RGBColor(233, 255, 236))

# output
out = Path(r"C:\Users\jiang\.openclaw\workspace\agents\ppt-logic-assistant\output\data-cleaning-agent-slide-v2.pptx")
out.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(out))
print(str(out))
