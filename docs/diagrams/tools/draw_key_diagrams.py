"""Draw the hand-laid-out architecture diagrams as self-contained SVG files.

The output uses only SVG shapes and Arial text (no scripts, no embedded HTML), so it
looks the same in every browser and in GitHub's light and dark themes.

Usage:  python docs/diagrams/tools/draw_key_diagrams.py
Writes: docs/diagrams/system-architecture.svg, ai-service-architecture.svg, deployment.svg,
        dfd-level-0.svg, dfd-level-1.svg and delivery-pipeline.svg
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
INK, MUTED, LINE = '#0f172a', '#475569', '#64748b'
STYLES = {
    'person':    dict(fill='#dbeafe', stroke='#2563eb', text=INK),
    'container': dict(fill='#1e3a8a', stroke='#1e3a8a', text='#ffffff'),
    'store':     dict(fill='#0f766e', stroke='#115e59', text='#ffffff'),
    'external':  dict(fill='#f1f5f9', stroke='#94a3b8', text=INK),
    'step':      dict(fill='#eff6ff', stroke='#60a5fa', text=INK),
}


class Svg:
    def __init__(self, width, height):
        self.w, self.h, self.parts = width, height, []

    def add(self, markup):
        self.parts.append(markup)

    def text(self, x, y, s, size=14, weight='normal', color=INK, anchor='middle'):
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')

    def lines(self, cx, cy, rows, color):
        """rows: (text, size, weight) tuples, centred vertically on cy."""
        total = sum(size * 1.35 for _, size, _ in rows)
        y = cy - total / 2
        for t, size, weight in rows:
            y += size * 1.35
            self.text(cx, round(y - size * 0.32, 1), t, size, weight, color)

    def box(self, x, y, w, h, kind, title, *subs, rx=10):
        st = STYLES[kind]
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{st["fill"]}" '
                 f'stroke="{st["stroke"]}" stroke-width="1.5"/>')
        self.lines(x + w / 2, y + h / 2, [(title, 15, 'bold')] + [(s, 13, 'normal') for s in subs], st['text'])

    def cylinder(self, x, y, w, h, title, *subs):
        st, e = STYLES['store'], 14
        self.add(f'<path d="M{x},{y + e} A{w / 2},{e} 0 0 1 {x + w},{y + e} V{y + h - e} '
                 f'A{w / 2},{e} 0 0 1 {x},{y + h - e} Z" fill="{st["fill"]}" stroke="{st["stroke"]}" stroke-width="1.5"/>')
        self.add(f'<ellipse cx="{x + w / 2}" cy="{y + e}" rx="{w / 2}" ry="{e}" fill="#2dd4bf" '
                 f'fill-opacity="0.35" stroke="{st["stroke"]}" stroke-width="1.5"/>')
        self.lines(x + w / 2, y + h / 2 + e / 2, [(title, 15, 'bold')] + [(s, 13, 'normal') for s in subs], st['text'])

    def circle(self, cx, cy, r, *rows):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#1e3a8a" stroke="#1e3a8a"/>')
        self.lines(cx, cy, [(rows[0], 18, 'bold')] + [(s, 15, 'bold') for s in rows[1:]], '#ffffff')

    def boundary(self, x, y, w, h, label):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#f8fafc" stroke="#94a3b8" '
                 f'stroke-width="1.5" stroke-dasharray="7 5"/>')
        self.text(x + 18, y + 26, label, 14, 'bold', MUTED, anchor='start')

    def label(self, x, y, s, size=12.5):
        w = len(s) * size * 0.56 + 14
        self.add(f'<rect x="{x - w / 2:.1f}" y="{y - size * 1.05:.1f}" width="{w:.1f}" height="{size * 1.55:.1f}" '
                 f'rx="4" fill="#ffffff" stroke="#e2e8f0"/>')
        self.text(x, y, s, size, 'normal', MUTED)

    def arrow(self, pts, both=False):
        d = 'M' + ' L'.join(f'{x},{y}' for x, y in pts)
        start = ' marker-start="url(#arrow)"' if both else ''
        self.add(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="1.8" marker-end="url(#arrow)"{start}/>')

    def legend(self, x, y, items):
        for kind, name in items:
            st = STYLES[kind]
            self.add(f'<rect x="{x}" y="{y - 12}" width="16" height="16" rx="3" fill="{st["fill"]}" stroke="{st["stroke"]}"/>')
            self.text(x + 24, y + 1, name, 12.5, 'normal', MUTED, anchor='start')
            x += 24 + len(name) * 7 + 28

    def save(self, name, title):
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" font-family="Arial, Helvetica, sans-serif" role="img" '
            f'aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n'
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker></defs>\n'
            f'<rect x="0.75" y="0.75" width="{self.w - 1.5}" height="{self.h - 1.5}" rx="16" fill="#ffffff" '
            'stroke="#e2e8f0" stroke-width="1.5"/>\n')
        with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + head + '\n'.join(self.parts) + '\n</svg>\n')
        print('wrote', name)


def system_architecture():
    s = Svg(1440, 660)
    s.box(40, 260, 200, 120, 'person', 'Users', 'customers · shop owner', 'tailors · any browser', rx=60)
    s.boundary(300, 95, 830, 500, 'Nandana Textile platform')
    s.box(340, 145, 240, 120, 'container', 'Web app', 'Next.js 16 · React 19', 'storefront · admin', 'worker portal')
    s.box(680, 145, 260, 120, 'container', 'API', 'NestJS 11 · Prisma', 'auth · orders · payments', 'stock ledger · production')
    s.box(680, 415, 260, 120, 'container', 'AI service', 'FastAPI · Python 3.12', 'assistants · analytics', 'demand forecasts')
    s.cylinder(340, 405, 240, 140, 'PostgreSQL 16', 'system of record', 'PII-free analytics views')
    s.boundary(1180, 95, 220, 500, 'External services')
    s.box(1200, 145, 180, 70, 'external', 'PayHere', 'card payments')
    s.box(1200, 255, 180, 70, 'external', 'Cloudinary', 'product images')
    s.box(1200, 365, 180, 70, 'external', 'Resend', 'transactional email')
    s.box(1200, 475, 180, 70, 'external', 'Groq', 'language model')
    s.arrow([(240, 305), (290, 305), (290, 205), (340, 205)]); s.label(290, 260, 'HTTPS')
    s.arrow([(140, 260), (140, 55), (810, 55), (810, 145)]); s.label(470, 59, 'REST /api/v1 · JWT')
    s.arrow([(580, 205), (680, 205)]); s.label(630, 190, 'uploads', 11.5)
    s.arrow([(810, 265), (810, 415)]); s.label(810, 345, 'X-Internal-Key')
    s.arrow([(680, 240), (630, 240), (630, 445), (580, 445)]); s.label(630, 345, 'read / write')
    s.arrow([(680, 495), (580, 495)]); s.label(630, 520, 'read-only', 11.5)
    s.arrow([(940, 180), (1200, 180)], both=True); s.label(1070, 166, 'checkout · signed notify')
    s.arrow([(940, 215), (1040, 215), (1040, 290), (1200, 290)]); s.label(1120, 277, 'photo uploads')
    s.arrow([(940, 250), (1000, 250), (1000, 400), (1200, 400)]); s.label(1100, 387, 'emails')
    s.arrow([(940, 510), (1200, 510)]); s.label(1070, 497, 'prompts')
    s.legend(320, 632, [('person', 'Person'), ('container', 'Container'), ('store', 'Data store'),
                        ('external', 'External service')])
    s.save('system-architecture.svg', 'Nandana Textile system architecture (C4 container view)')


def ai_service_architecture():
    a = Svg(1460, 710)
    a.box(40, 275, 210, 130, 'external', 'NestJS API', 'AI gateway', 'timeout and fallback', 'to catalogue search')
    a.label(215, 64, 'POST /v1/chat/customer', 11.5)
    a.label(215, 86, 'POST /v1/chat/business', 11.5)
    a.label(215, 108, 'POST /v1/analytics/*', 11.5)
    a.boundary(300, 40, 820, 620, 'AI service · FastAPI')
    a.box(330, 85, 760, 60, 'container', 'Internal-key and role guard', 'main.py · every route except /health', rx=8)
    a.arrow([(145, 275), (145, 130), (330, 130)])
    lanes = [
        (330, 'Customer assistant', [('Full-text retrieval', 'retrieval.py'), ('Recommendation prompt', 'chat.py'),
                                     ('Validate IDs, real prices', 'stock read from the database')]),
        (590, 'Business assistant', [('Tool selection', 'business.py'), ('Whitelisted SQL tools', 'tools.py'),
                                     ('Number grounding check', 'grounding.py')]),
        (850, 'Analytics', [('Trends, slow movers', 'reorder · analytics.py'), ('Holt-Winters forecast', 'forecasting.py')]),
    ]
    for x, name, steps in lanes:
        w = 240
        a.add(f'<rect x="{x}" y="185" width="{w}" height="335" rx="10" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2"/>')
        a.text(x + w / 2, 211, name, 14, 'bold', MUTED)
        a.arrow([(x + w / 2, 145), (x + w / 2, 185)])
        y = 228
        for i, (title, sub) in enumerate(steps):
            a.box(x + 18, y, w - 36, 70, 'step', title, sub, rx=8)
            if i < len(steps) - 1:
                a.arrow([(x + w / 2, y + 70), (x + w / 2, y + 95)])
            y += 95
    a.box(330, 560, 500, 70, 'container', 'LLM client · llm.py', 'Groq · OpenAI-compatible · Anthropic', rx=8)
    a.arrow([(450, 520), (450, 560)])
    a.arrow([(710, 520), (710, 560)])
    a.cylinder(1170, 150, 260, 180, 'PostgreSQL', 'read-only role', 'products · categories · inventory',
               'ai_sales_facts · ai_inventory_facts')
    a.arrow([(1090, 352), (1135, 352), (1135, 240), (1170, 240)]); a.label(1135, 300, 'read-only SQL', 11.5)
    a.box(1170, 560, 260, 70, 'external', 'Groq', 'hosted language model')
    a.arrow([(830, 595), (1170, 595)]); a.label(1000, 581, 'prompt with retrieved facts only', 11.5)
    for i, line in enumerate(['The model chooses only among', 'retrieved products, never writes', 'SQL, and every figure is checked', 'against the query results.']):
        a.text(1300, 385 + i * 19, line, 12.5, 'normal', MUTED)
    a.legend(330, 688, [('container', 'Service part'), ('step', 'Processing step'), ('store', 'Data store'),
                        ('external', 'External system')])
    a.save('ai-service-architecture.svg', 'Nandana Textile AI service architecture (C4 component view)')


def dfd_level_0():
    """Context DFD in Gane & Sarson notation: one process, external entities, labelled one-way flows."""
    d = Svg(1360, 660)
    px, pw, py, ph = 560, 240, 50, 540
    d.add(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="#1e3a8a" stroke="#1e3a8a"/>')
    d.add(f'<line x1="{px}" y1="{py + 54}" x2="{px + pw}" y2="{py + 54}" stroke="#93c5fd" stroke-width="1.5"/>')
    d.text(px + pw / 2, py + 35, '0', 20, 'bold', '#ffffff')
    d.lines(px + pw / 2, py + ph / 2 + 20, [('Nandana Textile', 18, 'bold'), ('platform', 18, 'bold'),
                                              ('storefront · back office', 13, 'normal'),
                                              ('worker portal · AI', 13, 'normal')], '#ffffff')
    left = [('Customer', 165, 'orders, measurements, questions', 'catalogue, invoices, answers'),
            ('Shop owner', 335, 'products, order actions, questions', 'reports, alerts, insights'),
            ('Worker', 505, 'task progress, QC results', 'assigned tasks, measurements')]
    right = [('PayHere', 165, 'signed payment notification', 'payment request'),
             ('Resend email', 335, None, 'codes, receipts, alerts'),
             ('Groq LLM', 505, 'generated reply', 'prompt with catalogue facts')]
    for name, y, inbound, outbound in left:
        d.box(60, y - 45, 200, 90, 'external', name)
        d.arrow([(260, y - 18), (px, y - 18)]); d.label(410, y - 14, inbound)
        d.arrow([(px, y + 18), (260, y + 18)]); d.label(410, y + 22, outbound)
    for name, y, inbound, outbound in right:
        d.box(1100, y - 45, 200, 90, 'external', name)
        if inbound:
            d.arrow([(1100, y - 18), (px + pw, y - 18)]); d.label(950, y - 14, inbound)
            d.arrow([(px + pw, y + 18), (1100, y + 18)]); d.label(950, y + 22, outbound)
        else:
            d.arrow([(px + pw, y), (1100, y)]); d.label(950, y + 4, outbound)
    d.legend(410, 630, [('external', 'External entity'), ('container', 'Process')])
    d.text(980, 631, 'Each arrow is one data flow, in the direction shown.', 12.5, 'normal', MUTED)
    d.save('dfd-level-0.svg', 'Nandana Textile data flow diagram, level 0 (context)')


def process(svg, x, y, num, *title, w=200, h=90):
    """Gane & Sarson process: rounded rectangle with a numbered header band."""
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#1e3a8a" stroke="#1e3a8a"/>')
    svg.add(f'<line x1="{x}" y1="{y + 26}" x2="{x + w}" y2="{y + 26}" stroke="#93c5fd" stroke-width="1.2"/>')
    svg.text(x + w / 2, y + 18, num, 13, 'bold', '#bfdbfe')
    svg.lines(x + w / 2, y + 26 + (h - 26) / 2, [(t, 14, 'bold') for t in title], '#ffffff')


def store(svg, x, y, w, sid, name, h=40):
    """Gane & Sarson data store: open-ended rectangle with an ID compartment."""
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ccfbf1" stroke="none"/>')
    svg.add(f'<path d="M{x + w},{y} H{x} V{y + h} H{x + w}" fill="none" stroke="#0f766e" stroke-width="1.6"/>')
    svg.add(f'<line x1="{x + 40}" y1="{y}" x2="{x + 40}" y2="{y + h}" stroke="#0f766e" stroke-width="1.6"/>')
    svg.text(x + 20, y + h / 2 + 5, sid, 13, 'bold', '#0f766e')
    svg.text(x + 40 + (w - 40) / 2, y + h / 2 + 5, name, 13, 'normal', INK)


def dfd_level_1():
    d = Svg(1540, 800)
    STYLES['storekey'] = dict(fill='#ccfbf1', stroke='#0f766e', text=INK)
    d.box(30, 130, 160, 80, 'external', 'Customer')
    d.box(30, 410, 160, 80, 'external', 'Shop owner')
    d.box(1340, 130, 160, 80, 'external', 'PayHere')
    d.box(1340, 410, 160, 80, 'external', 'Worker')
    process(d, 300, 125, '1', 'Accounts and', 'authentication')
    process(d, 650, 125, '3', 'Orders')
    process(d, 1000, 125, '4', 'Payments')
    process(d, 300, 405, '6', 'AI assistance', 'and analytics')
    process(d, 650, 405, '2', 'Catalogue', 'and stock')
    process(d, 1000, 405, '5', 'Production')
    store(d, 310, 280, 180, 'D1', 'Users and sessions')
    store(d, 760, 280, 180, 'D3', 'Orders and items')
    store(d, 960, 280, 170, 'D4', 'Payments')
    store(d, 300, 560, 140, 'D6', 'Sales views')
    store(d, 720, 560, 180, 'D2', 'Products, stock')
    store(d, 1010, 560, 180, 'D5', 'Production tasks')
    d.box(380, 640, 170, 60, 'external', 'Groq LLM')
    # customer flows
    d.arrow([(190, 170), (300, 170)]); d.label(245, 156, 'sign-in', 11.5)
    d.arrow([(110, 130), (110, 60), (760, 60), (760, 125)]); d.label(430, 60, 'cart, address, measurements')
    d.arrow([(150, 210), (150, 375), (360, 375), (360, 405)]); d.label(255, 375, 'shopping question')
    # shop owner flows
    d.arrow([(190, 450), (300, 450)]); d.label(245, 436, 'questions', 11.5)
    d.arrow([(110, 490), (110, 740), (950, 740), (950, 470), (850, 470)]); d.label(530, 740, 'products, stock adjustments')
    # store access
    d.arrow([(400, 215), (400, 280)], both=True)
    d.arrow([(820, 215), (820, 280)], both=True)
    d.arrow([(1040, 215), (1040, 280)], both=True)
    d.arrow([(800, 495), (800, 560)], both=True)
    d.arrow([(1100, 495), (1100, 560)], both=True)
    d.arrow([(360, 560), (360, 495)]); d.label(360, 532, 'sales facts', 11.5)
    d.arrow([(720, 580), (600, 580), (600, 470), (500, 470)]); d.label(600, 525, 'catalogue, stock', 11.5)
    d.arrow([(455, 495), (455, 640)], both=True); d.label(505, 615, 'prompts', 11.5)
    # order to delivery chain
    d.arrow([(700, 215), (700, 405)]); d.label(700, 250, 'reserve or release stock', 11.5)
    d.arrow([(850, 170), (1000, 170)]); d.label(925, 156, 'payment request', 11.5)
    d.arrow([(1200, 170), (1340, 170)], both=True); d.label(1270, 156, 'checkout · notify', 11.5)
    d.arrow([(1180, 215), (1180, 405)]); d.label(1180, 362, 'confirmed order', 11.5)
    d.arrow([(1340, 450), (1200, 450)]); d.label(1270, 436, 'start, complete, QC', 11.5)
    d.arrow([(1000, 425), (960, 425), (960, 345), (870, 345), (870, 320)]); d.label(930, 385, 'completed order', 11.5)
    d.legend(560, 785, [('external', 'External entity'), ('container', 'Process'), ('storekey', 'Data store')])
    d.save('dfd-level-1.svg', 'Nandana Textile data flow diagram, level 1')


def deployment():
    s = Svg(1150, 680)
    s.box(30, 260, 150, 90, 'person', 'Users', 'web and mobile', rx=45)
    s.boundary(220, 70, 250, 240, 'Vercel')
    s.box(240, 115, 210, 80, 'container', 'Edge network', 'CDN · HTTPS', rx=8)
    s.box(240, 215, 210, 80, 'container', 'Next.js app', 'storefront · admin', rx=8)
    s.arrow([(345, 195), (345, 215)])
    s.boundary(520, 70, 270, 400, 'Render')
    s.box(540, 120, 230, 90, 'container', 'API web service', 'Docker · backend/Dockerfile', rx=8)
    s.box(540, 330, 230, 90, 'container', 'AI web service', 'Docker · ai/Dockerfile', rx=8)
    s.arrow([(655, 210), (655, 330)]); s.label(655, 275, 'X-Internal-Key', 11.5)
    s.boundary(220, 340, 250, 230, 'Neon')
    s.cylinder(250, 385, 190, 160, 'PostgreSQL 16', 'pooled and direct', 'connections')
    s.boundary(850, 70, 270, 400, 'Managed services')
    s.box(870, 105, 230, 64, 'external', 'PayHere', 'card payments')
    s.box(870, 195, 230, 64, 'external', 'Cloudinary', 'images')
    s.box(870, 285, 230, 64, 'external', 'Resend', 'email')
    s.box(870, 375, 230, 64, 'external', 'Groq', 'language model')
    s.box(540, 560, 230, 70, 'external', 'cron-job.org', 'keep-alive pings')
    s.arrow([(180, 290), (205, 290), (205, 155), (240, 155)]); s.label(205, 230, 'HTTPS', 11.5)
    s.arrow([(105, 260), (105, 40), (655, 40), (655, 120)]); s.label(380, 40, 'API calls')
    s.arrow([(540, 190), (495, 190), (495, 465), (440, 465)]); s.label(495, 330, 'SQL', 11.5)
    s.arrow([(630, 420), (630, 505), (440, 505)]); s.label(535, 505, 'read-only', 11.5)
    s.arrow([(770, 137), (870, 137)], both=True)
    s.arrow([(770, 165), (815, 165), (815, 227), (870, 227)])
    s.arrow([(770, 195), (795, 195), (795, 317), (870, 317)])
    s.arrow([(770, 407), (870, 407)])
    s.arrow([(720, 560), (720, 470)]); s.label(720, 515, 'pings', 11.5)
    s.legend(330, 660, [('person', 'Users'), ('container', 'Deployed unit'), ('store', 'Database'),
                        ('external', 'External service')])
    s.save('deployment.svg', 'Nandana Textile production deployment')


def delivery_pipeline():
    s = Svg(1400, 430)
    s.box(30, 145, 170, 70, 'container', 'Feature branch', rx=8)
    s.box(240, 145, 170, 70, 'container', 'Pull request', rx=8)
    s.boundary(450, 40, 420, 280, 'GitHub Actions CI')
    s.box(475, 85, 370, 60, 'step', 'API', 'build · unit and integration tests · reconcile', rx=8)
    s.box(475, 160, 370, 60, 'step', 'Web app', 'lint · type check · build', rx=8)
    s.box(475, 235, 370, 60, 'step', 'End-to-end', 'Cypress · Playwright smoke', rx=8)
    s.box(930, 145, 170, 70, 'container', 'Merge to main', rx=8)
    s.box(1160, 85, 210, 70, 'external', 'Vercel', 'deploys the web app')
    s.box(1160, 205, 210, 70, 'external', 'Render', 'deploys API and AI service')
    s.arrow([(200, 180), (240, 180)])
    s.arrow([(410, 180), (450, 180)])
    s.arrow([(870, 180), (930, 180)]); s.label(900, 166, 'all green', 11.5)
    s.arrow([(1100, 165), (1130, 165), (1130, 120), (1160, 120)])
    s.arrow([(1100, 195), (1130, 195), (1130, 240), (1160, 240)])
    s.text(1265, 300, 'Render applies database', 12.5, 'normal', MUTED)
    s.text(1265, 318, 'migrations on start.', 12.5, 'normal', MUTED)
    s.box(30, 340, 170, 60, 'external', 'Nightly schedule')
    s.box(240, 340, 260, 60, 'step', 'Full Playwright suite', 'every browser test', rx=8)
    s.arrow([(200, 370), (240, 370)])
    s.save('delivery-pipeline.svg', 'Nandana Textile delivery pipeline')


if __name__ == '__main__':
    system_architecture()
    ai_service_architecture()
    dfd_level_0()
    dfd_level_1()
    deployment()
    delivery_pipeline()
