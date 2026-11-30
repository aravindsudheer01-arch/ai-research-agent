"""Turn the agent's report into downloadable Markdown or a simple PDF."""
from html import escape
from io import BytesIO
import re
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


def report_markdown(report):
    sources = '\n'.join(f'- {url}' for url in report.sources)
    title = '' if report.summary.lstrip().startswith('# ') else f'# {report.topic}\n\n'
    return f'{title}{report.summary}\n\n## Sources retrieved\n\n{sources}\n\nSources were retrieved as search snippets. Check important claims against the originals.\n'


def report_pdf(report):
    output = BytesIO()
    styles = getSampleStyleSheet()
    styles['BodyText'].leading = 15
    styles['Heading2'].keepWithNext = True
    story = []
    for block in report_markdown(report).split('\n\n'):
        style = 'BodyText'
        if block.startswith('# '):
            style, block = 'Title', block[2:]
        elif block.startswith(('## ', '### ')):
            style, block = 'Heading2', block.lstrip('# ')
        if block.startswith('|'):
            rows = [[cell.strip() for cell in line.strip().strip('|').split('|')] for line in block.splitlines()]
            headers = rows[0]
            block = '\n\n'.join('; '.join(f'{label}: {value}' for label, value in zip(headers, row))
                                  for row in rows[1:] if any(c.strip('-: ') for c in row))
        # Keep the renderer small: plain text, headings and readable link URLs.
        block = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', block)
        block = block.replace('**', '').replace('`', '')
        for mark in ('‑', '–', '—', '‐'):
            block = block.replace(mark, '-')
        story.append(Paragraph(escape(block).replace('\n', '<br/>'), styles[style]))
        story.append(Spacer(1, 8))
    SimpleDocTemplate(output, pagesize=A4, leftMargin=48, rightMargin=48,
                      topMargin=48, bottomMargin=48, title=report.topic).build(story)
    return output.getvalue()
