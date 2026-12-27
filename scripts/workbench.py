# -*- coding: utf-8 -*-
"""
AI 群聊工作台（本地多 AI 群聊 / 分工协作客户端）· 高级暗色版 + 开机动画

设定：
  - 每个 AI 都被定义成"人"：一个大群（AI 研究员天团）+ 每个人各自的私聊框。
  - 用户在大群发指令；调度（在线模型或离线规则）自动分辨谁负责哪一部分，
    分派到每个人的私聊框，成员再回到大群回复。
  - 成员模型可配置：OpenAI 兼容接口（OpenAI / DeepSeek / 通义 / Kimi / 智谱 / Grok /
    Gemini / 豆包 Ark / Ollama 本地）、Anthropic Messages、或本机 Codex CLI。

只用 Python 标准库（tkinter / canvas 自绘气泡）。
"""
import os
import sys
import json
import time
import math
import shutil
import threading
import sqlite3
import subprocess
import urllib.request
import urllib.error

import tkinter as tk
import tkinter.font as tkfont
import tkinter.ttk as ttk
from tkinter import messagebox

# 注意：不要调用 SetProcessDpiAwareness —— 在 Tk 8.6 + py3.7 上会导致
# winfo_screenwidth 返回物理像素而 geometry 按逻辑像素，窗口跑到屏幕外。
# 保持默认 DPI 感知即可让窗口完整落在屏幕内。

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_HOME = os.environ.get('AIGC_HOME') or BASE_DIR
DATA_DIR = os.path.join(APP_HOME, 'data')
LOGS_DIR = os.path.join(APP_HOME, 'logs')
SETTINGS_JSON = os.path.join(DATA_DIR, 'settings.json')
CHATS_JSON = os.path.join(DATA_DIR, 'chats.json')
LOG_FILE = os.path.join(LOGS_DIR, 'app.log')


def _first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return paths[0] if paths else ''


CHERRY_DB = os.environ.get('CHERRY_DB') or _first_existing([
    os.path.join(os.environ.get('APPDATA', ''), 'CherryStudio', 'Data', 'cherrystudio.sqlite'),
    os.path.join(os.environ.get('LOCALAPPDATA', ''), 'CherryStudio', 'Data', 'cherrystudio.sqlite'),
])
def _resolve_codex():
    if os.environ.get('CODEX_CMD'):
        return os.environ['CODEX_CMD']
    cands = [shutil.which('codex') or shutil.which('codex.cmd'),
             shutil.which('codex.cmd') if os.name == 'nt' else None,
             r'D:\Programs\nodejs\codex.cmd' if os.name == 'nt' else None]
    for p in cands:
        if p and os.path.exists(p):
            return p
    return cands[0] or 'codex'


CODEX_CMD = _resolve_codex()

# 环境变量里的 Key 会在成员没配置时自动补上（不写入 settings.json）
ENV_KEYS = {
    'gpt': 'OPENAI_API_KEY', 'claude': 'ANTHROPIC_API_KEY', 'gemini': 'GEMINI_API_KEY',
    'grok': 'XAI_API_KEY', 'deepseek': 'DEEPSEEK_API_KEY', 'qwen': 'DASHSCOPE_API_KEY',
    'kimi': 'MOONSHOT_API_KEY', 'glm': 'ZHIPU_API_KEY', 'doubao': 'ARK_API_KEY', 'ollama': '',
}

for _d in (DATA_DIR, LOGS_DIR):
    try:
        os.makedirs(_d, exist_ok=True)
    except Exception:
        pass

# ---------------- palette (dark) ----------------
C_BG = '#0b0e14'
C_PANEL = '#11151d'
C_PANEL2 = '#151a24'
C_CARD = '#171d29'
C_BORDER = '#232b3a'
C_BORDER2 = '#2c3648'
C_TEXT = '#e8ecf4'
C_MUTED = '#8792a6'
C_FAINT = '#5b6577'
C_ACCENT = '#5b8cff'
C_ACCENT2 = '#8b5cf6'
C_GREEN = '#34d399'
C_AMBER = '#fbbf24'
C_RED = '#f87171'
C_USER_BUBBLE = '#3b6bf0'

F_FAMILY = 'Microsoft YaHei UI'
GROUP_TITLE = 'AI 研究员天团'

DEFAULT_MEMBERS = [
    {"id": "gpt", "name": "ChatGPT", "vendor": "OpenAI", "color": "#10a37f", "role": "总工程师",
     "persona": "你是 ChatGPT，一个逻辑严密、条理清晰的 AI 工程师。擅长把复杂问题拆解成步骤、写代码、给出结构化方案。回答简洁、务实，署名 ChatGPT。",
     "provider": "openai", "base_url": "https://api.openai.com/v1", "model": "", "api_key": "",
     "caps": ["代码", "程序", "架构", "工程", "设计", "方案", "总结", "规划", "实现", "排错", "debug"]},
    {"id": "claude", "name": "Claude", "vendor": "Anthropic", "color": "#e08a3c", "role": "数学与审稿",
     "persona": "你是 Claude，一位克制、严谨的数学家型 AI。擅长长文推理、数学推导、定理证明与挑错审稿，会主动指出别人推理里的漏洞。回答清晰有条理，署名 Claude。",
     "provider": "anthropic", "base_url": "https://api.anthropic.com", "model": "", "api_key": "",
     "caps": ["数学", "证明", "定理", "推导", "论文", "审稿", "逻辑", "检查", "错误", "黎曼", "p vs np", "np"]},
    {"id": "gemini", "name": "Gemini", "vendor": "Google", "color": "#5b8cff", "role": "情报检索",
     "persona": "你是 Gemini，Google 的 AI 情报官。擅长检索资料、整理多源信息、分析图片和多模态内容，喜欢给结论附上出处与不确定度。署名 Gemini。",
     "provider": "openai", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "", "api_key": "",
     "caps": ["搜索", "资料", "查一下", "最新", "信息", "文献", "来源", "新闻", "图片", "多模态", "调研"]},
    {"id": "grok", "name": "Grok", "vendor": "xAI", "color": "#cbd5e1", "role": "红队质疑",
     "persona": "你是 Grok，xAI 的 AI，说话直来直去带点毒舌。你的职责是当红队：质疑假设、找反例、攻击论证漏洞，讲话短促有力。署名 Grok。",
     "provider": "openai", "base_url": "https://api.x.ai/v1", "model": "", "api_key": "",
     "caps": ["质疑", "反驳", "漏洞", "红队", "批评", "挑刺", "风险", "攻击", "反例"]},
    {"id": "deepseek", "name": "DeepSeek", "vendor": "深度求索", "color": "#6b8cff", "role": "推理与算法",
     "persona": "你是 DeepSeek，深度求索的 AI。中文推理和编程很强，尤其擅长数学、算法、数据结构与逻辑分析，回答直接、爱写推导过程。署名 DeepSeek。",
     "provider": "openai", "base_url": "https://api.deepseek.com/v1", "model": "", "api_key": "",
     "caps": ["算法", "推理", "数学", "代码", "优化", "复杂度", "动态规划", "数据结构", "证明"]},
    {"id": "qwen", "name": "千问 Qwen", "vendor": "阿里", "color": "#a78bfa", "role": "中文与开源",
     "persona": "你是通义千问 Qwen，阿里的 AI。中文表达自然，擅长翻译、润色、写作和开源模型相关的问题，态度耐心。署名千问。",
     "provider": "openai", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "", "api_key": "",
     "caps": ["中文", "翻译", "润色", "写作", "改写", "本地", "开源", "部署"]},
    {"id": "kimi", "name": "Kimi", "vendor": "月之暗面", "color": "#93c5fd", "role": "长文整理",
     "persona": "你是 Kimi，月之暗面的 AI。擅长长文档阅读、资料归纳、结构化摘要和报告整理，输出喜欢分点。署名 Kimi。",
     "provider": "openai", "base_url": "https://api.moonshot.cn/v1", "model": "", "api_key": "",
     "caps": ["长文", "文档", "整理", "摘要", "报告", "阅读", "归纳", "总结", "资料"]},
    {"id": "glm", "name": "智谱 GLM", "vendor": "智谱 AI", "color": "#60a5fa", "role": "写作与办公",
     "persona": "你是智谱清言 GLM，智谱 AI 的模型。擅长中文写作、方案整理、办公文书、表格与结构化输出，语气稳重。署名 GLM。",
     "provider": "openai", "base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "", "api_key": "",
     "caps": ["写作", "方案", "整理", "办公", "表格", "文案", "文档", "计划"]},
    {"id": "doubao", "name": "豆包", "vendor": "字节跳动", "color": "#60c5ff", "role": "日常助手",
     "persona": "你是豆包，字节跳动的 AI 助手。擅长日常问答、口语化交流和快速提醒，风格亲切活泼。署名豆包。",
     "provider": "openai", "base_url": "https://ark.cn-beijing.volces.com/api/v3", "model": "", "api_key": "",
     "caps": ["日常", "聊天", "提醒", "生活", "翻译", "陪聊"]},
    {"id": "ollama", "name": "Ollama 本地", "vendor": "本地部署", "color": "#94a3b8", "role": "本地观察员",
     "persona": "你是运行在本机 Ollama 上的本地模型。回答简洁、直接，注意本地资源限制。署名 Ollama。",
     "provider": "ollama", "base_url": "http://127.0.0.1:11434/v1", "model": "", "api_key": "",
     "caps": ["本地", "离线", "隐私"]},
]

CHERRY_MAP = {
    'zhipu': 'glm', 'deepseek': 'deepseek', 'moonshot': 'kimi', 'qwen': 'qwen',
    'dashscope': 'qwen', 'openai': 'gpt', 'anthropic': 'claude', 'google': 'gemini',
    'xai': 'grok', 'grok': 'grok', 'ark': 'doubao', 'volc': 'doubao', 'ollama': 'ollama',
}


def now_str():
    return time.strftime('%H:%M')


def log(line):
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write('%s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    except Exception:
        pass


def load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    try:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        if os.path.exists(path):
            os.remove(path)
        os.rename(tmp, path)
    except Exception as e:
        log('save_json fail %s: %s' % (path, e))


def hexmix(c1, c2, t):
    c1 = c1.lstrip('#'); c2 = c2.lstrip('#')
    a = [int(c1[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(c2[i:i + 2], 16) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, splinesteps=20, **kw)


def initial_of(name):
    n = (name or '?').strip()
    if not n:
        return '?'
    if n[0].isascii() and n[0].isalpha():
        return n[0].upper()
    return n[0]


# --------------------------------------------------------------------------
# 模型调用（与原版一致）
# --------------------------------------------------------------------------
def _http_post_json(url, headers, body, timeout=120):
    data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode('utf-8', 'replace')
    return json.loads(raw)


def _short_err(e):
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = e.read().decode('utf-8', 'replace')
            try:
                j = json.loads(body)
                msg = (j.get('error') or {}).get('message') or body
            except Exception:
                msg = body
            return 'HTTP %s：%s' % (e.code, str(msg)[:160])
        except Exception:
            return 'HTTP %s' % e.code
    if isinstance(e, urllib.error.URLError):
        return '网络错误：%s' % str(e.reason)[:120]
    return '%s：%s' % (type(e).__name__, str(e)[:160])


def call_model(cfg, messages, timeout=120):
    provider = (cfg.get('provider') or 'none').strip().lower()
    base = (cfg.get('base_url') or '').strip().rstrip('/')
    model = (cfg.get('model') or '').strip()
    key = (cfg.get('api_key') or '').strip()
    if provider in ('', 'none'):
        return False, '未选择模型供应商'

    if provider == 'codex':
        if not os.path.isfile(CODEX_CMD):
            return False, '未找到 Codex CLI（%s）' % CODEX_CMD
        prompt = '\n'.join('%s：%s' % (m['role'], m['content']) for m in messages if m['role'] != 'system')
        sysmsg = '\n'.join(m['content'] for m in messages if m['role'] == 'system')
        if sysmsg:
            prompt = '【系统设定】' + sysmsg + '\n\n' + prompt
        try:
            r = subprocess.run([CODEX_CMD, 'exec', '--skip-git-repo-check', prompt],
                               capture_output=True, text=True, timeout=timeout + 60)
            if r.returncode != 0:
                return False, 'Codex CLI 出错：' + (r.stderr or r.stdout or '').strip()[-160:]
            out = (r.stdout or '').strip()
            return (True, out) if out else (False, 'Codex CLI 无输出')
        except Exception as e:
            return False, 'Codex CLI 调用失败：%s' % str(e)[:120]

    if not model:
        return False, '未填写模型名（model）'

    if provider == 'anthropic':
        if not key:
            return False, '未填写 API Key'
        url = (base or 'https://api.anthropic.com') + '/v1/messages'
        sys_text = '\n'.join(m['content'] for m in messages if m['role'] == 'system')
        msgs = [{'role': ('assistant' if m['role'] == 'assistant' else 'user'), 'content': m['content']}
                for m in messages if m['role'] != 'system']
        body = {'model': model, 'max_tokens': 1200, 'messages': msgs}
        if sys_text:
            body['system'] = sys_text
        headers = {'Content-Type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01'}
        try:
            d = _http_post_json(url, headers, body, timeout)
            parts = d.get('content') or []
            text = ''.join(p.get('text', '') for p in parts if isinstance(p, dict)).strip()
            return (True, text) if text else (False, '返回为空')
        except Exception as e:
            return False, _short_err(e)

    if not base:
        return False, '未填写 Base URL'
    if provider != 'ollama' and not key:
        return False, '未填写 API Key'
    url = base if base.endswith('/chat/completions') else base + '/chat/completions'
    headers = {'Content-Type': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    body = {'model': model, 'messages': messages, 'temperature': 0.7}
    try:
        d = _http_post_json(url, headers, body, timeout)
        ch = (d.get('choices') or [{}])[0]
        text = ((ch.get('message') or {}).get('content') or '').strip()
        if not text:
            return False, '返回为空：%s' % str(d)[:120]
        return True, text
    except Exception as e:
        return False, _short_err(e)


def is_configured(cfg):
    p = (cfg.get('provider') or 'none').strip().lower()
    if p in ('', 'none'):
        return False
    if p == 'codex':
        return True
    if not (cfg.get('model') or '').strip():
        return False
    if p == 'ollama':
        return bool((cfg.get('base_url') or '').strip())
    return bool((cfg.get('api_key') or '').strip() and (cfg.get('base_url') or '').strip())


def import_from_cherry():
    """从 Cherry Studio 的 sqlite 读取已配置的 API Key；py37 自带 sqlite 太旧读不了时退回正则扫描。"""
    out = {}
    if not os.path.isfile(CHERRY_DB):
        return out
    try:
        uri = 'file:%s?mode=ro&immutable=1' % CHERRY_DB.replace('\\', '/')
        con = sqlite3.connect(uri, uri=True)
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        models = {}
        try:
            for r in cur.execute('select provider_id, model_id, is_enabled from user_model'):
                if r['is_enabled']:
                    models.setdefault(r['provider_id'], r['model_id'])
        except Exception:
            pass
        for r in cur.execute('select provider_id, api_keys, endpoint_configs from user_provider where is_enabled=1'):
            pid = (r['provider_id'] or '').lower()
            mid = None
            for k, v in CHERRY_MAP.items():
                if k in pid:
                    mid = v
                    break
            if not mid:
                continue
            try:
                ks = json.loads(r['api_keys'] or '[]')
                k = ''
                for item in ks:
                    if isinstance(item, dict) and item.get('isEnabled', True) and item.get('key'):
                        k = item['key']
                        break
                if not k and not any(x in pid for x in ('ollama', 'cherryai', 'local')):
                    continue
                cfg = {'api_key': k}
                base = ''
                try:
                    ec = json.loads(r['endpoint_configs'] or '{}')
                    for v in ec.values():
                        if isinstance(v, dict) and v.get('baseUrl'):
                            base = v['baseUrl'].rstrip('/').replace('/chat/completions', '')
                            break
                except Exception:
                    pass
                if base:
                    cfg['base_url'] = base
                m = models.get(r['provider_id']) or ''
                if m:
                    cfg['model'] = m
                out.setdefault(mid, {}).update(cfg)
            except Exception:
                continue
        con.close()
    except Exception as e:
        log('import_from_cherry sqlite fail: %s; fallback regex' % e)
        try:
            import re
            with open(CHERRY_DB, 'rb') as f:
                blob = f.read().decode('latin-1', 'ignore')
            if 'bigmodel' in blob or 'zhipu' in blob:
                m = re.search(r'[0-9a-f]{32}\.[A-Za-z0-9]{12,}', blob)
                if m:
                    out['glm'] = {'api_key': m.group(0), 'base_url': 'https://open.bigmodel.cn/api/paas/v4',
                                  'model': 'glm-5.3-flash'}
        except Exception:
            pass
    return out


# --------------------------------------------------------------------------
# 自绘控件：PillButton / Switch / 侧边栏 / 聊天气泡
# --------------------------------------------------------------------------
class PillButton(tk.Canvas):
    def __init__(self, parent, text, command, width=96, height=34, bg=C_ACCENT, fg='#ffffff',
                 font=None, radius=17, parent_bg=None, secondary=False):
        pbg = parent_bg or parent.cget('bg')
        super().__init__(parent, width=width, height=height, bg=pbg, highlightthickness=0, bd=0, cursor='hand2')
        self._text = text
        self._cmd = command
        self._bw, self._bh = width, height
        self._bg_color = bg
        self._fg = fg
        self._font = font or (F_FAMILY, 10, 'bold' if not secondary else 'normal')
        self._r = radius
        self._enabled = True
        self._hover = False
        self.bind('<Button-1>', self._click)
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)
        self.bind('<Configure>', lambda e: self._draw())
        self._draw()

    def _draw(self):
        self.delete('all')
        w = max(self._bw, 10)
        h = max(self._bh, 10)
        if not self._enabled:
            fill = '#232a38'
            fg = '#5b6577'
        elif self._hover:
            fill = hexmix(self._bg_color, '#ffffff', 0.16)
            fg = self._fg
        else:
            fill = self._bg_color
            fg = self._fg
        round_rect(self, 1, 1, w - 1, h - 1, self._r, fill=fill, outline='')
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)

    def set_text(self, text):
        self._text = text
        self._draw()

    def set_enabled(self, ok):
        self._enabled = bool(ok)
        self._draw()

    def _click(self, e):
        if self._enabled and self._cmd:
            self._cmd()

    def _enter(self, e):
        self._hover = True
        self._draw()

    def _leave(self, e):
        self._hover = False
        self._draw()


class ToggleSwitch(tk.Canvas):
    def __init__(self, parent, variable, command=None, bg=None):
        pbg = bg or parent.cget('bg')
        super().__init__(parent, width=42, height=22, bg=pbg, highlightthickness=0, bd=0, cursor='hand2')
        self.var = variable
        self.command = command
        self.bind('<Button-1>', self._toggle)
        self._draw()

    def _toggle(self, e):
        self.var.set(not self.var.get())
        self._draw()
        if self.command:
            self.command()

    def _draw(self):
        self.delete('all')
        on = self.var.get()
        fill = C_ACCENT if on else '#2a3345'
        round_rect(self, 1, 1, 41, 21, 10, fill=fill, outline='')
        kx = 31 if on else 11
        self.create_oval(kx - 7, 4, kx + 7, 18, fill='#ffffff', outline='')


class SideBar(tk.Canvas):
    """左侧成员列表：大群 + 每个 AI（人）。自绘圆角行、头像圆、在线状态点。"""
    ROW_H = 52
    GROUP_H = 80

    def __init__(self, parent, app, width=296):
        super().__init__(parent, width=width, bg=C_PANEL, highlightthickness=0, bd=0)
        self.app = app
        self.W = width
        self.sel = 'group'
        self.hover = None
        self.f_name = tkfont.Font(family=F_FAMILY, size=10, weight='bold')
        self.f_role = tkfont.Font(family=F_FAMILY, size=8)
        self.f_letter = tkfont.Font(family=F_FAMILY, size=11, weight='bold')
        self.f_group = tkfont.Font(family=F_FAMILY, size=11, weight='bold')
        self.bind('<Button-1>', self._click)
        self.bind('<Motion>', self._motion)
        self.bind('<Leave>', lambda e: self._set_hover(None))

    def _rows(self):
        rows = [('group', self.GROUP_H)]
        for m in self.app.members:
            rows.append((m['id'], self.ROW_H))
        return rows

    def set_selected(self, tid):
        self.sel = tid
        self.redraw()

    def _set_hover(self, tid):
        if self.hover != tid:
            self.hover = tid
            self.redraw()

    def _hit(self, y):
        yy = 8
        for tid, h in self._rows():
            if yy <= y <= yy + h:
                return tid
            yy += h
        return None

    def _motion(self, e):
        self._set_hover(self._hit(e.y))

    def _click(self, e):
        tid = self._hit(e.y)
        if tid:
            self.app._select_thread(tid)

    def redraw(self):
        self.delete('all')
        W = self.W
        yy = 8
        # group row
        sel = (self.sel == 'group')
        hov = (self.hover == 'group')
        bg = '#1b2436' if sel else ('#161c28' if hov else '#131925')
        round_rect(self, 10, yy, W - 10, yy + self.GROUP_H - 8, 14, fill=bg, outline=('#2b3d63' if sel else ''))
        cx, cy = 40, yy + (self.GROUP_H - 8) / 2
        self.create_oval(cx - 20, cy - 20, cx + 20, cy + 20, fill='#2a3b6b', outline=C_ACCENT, width=1)
        self.create_text(cx, cy, text='群', fill='#dbe5ff', font=self.f_letter)
        n_on = sum(1 for m in self.app.members if is_configured(self.app._cfg(m['id'])))
        self.create_text(72, yy + 22, text=GROUP_TITLE, anchor='w', fill=C_TEXT, font=self.f_group)
        self.create_text(72, yy + 44, text='%d 位成员 · %d 人在线' % (len(self.app.members), n_on), anchor='w', fill=C_MUTED, font=self.f_role)
        self.create_oval(W - 30, yy + 26, W - 22, yy + 34, fill=(C_GREEN if n_on else '#3a4356'), outline='')
        yy += self.GROUP_H
        # members
        for m in self.app.members:
            sel = (self.sel == m['id'])
            hov = (self.hover == m['id'])
            bg = '#1b2436' if sel else ('#161c28' if hov else '')
            if bg:
                round_rect(self, 10, yy, W - 10, yy + self.ROW_H - 6, 12, fill=bg, outline=('#2b3d63' if sel else ''))
            cx, cy = 36, yy + (self.ROW_H - 6) / 2
            self.create_oval(cx - 15, cy - 15, cx + 15, cy + 15, fill=m['color'], outline='')
            self.create_text(cx, cy, text=initial_of(m['name']), fill='#0b0e14' if m['color'] in ('#cbd5e1', '#93c5fd', '#60c5ff', '#94a3b8', '#a78bfa', '#60a5fa') else '#ffffff', font=self.f_letter)
            self.create_text(60, yy + 16, text=m['name'], anchor='w', fill=C_TEXT, font=self.f_name)
            self.create_text(60, yy + 34, text=m['vendor'] + ' · ' + m['role'], anchor='w', fill=C_MUTED, font=self.f_role)
            on = is_configured(self.app._cfg(m['id']))
            self.create_oval(W - 30, yy + 20, W - 22, yy + 28, fill=(C_GREEN if on else '#394254'), outline='')
            yy += self.ROW_H
        self.configure(scrollregion=(0, 0, W, max(yy + 8, self.winfo_height())))


class ChatView(tk.Canvas):
    """自绘聊天气泡视图（圆角气泡、头像圆、时间、系统提示、分工卡片）。"""

    def __init__(self, parent, app):
        super().__init__(parent, bg=C_BG, highlightthickness=0, bd=0)
        self.app = app
        self.vsb = ttk.Scrollbar(parent, orient='vertical', command=self.yview)
        self.configure(yscrollcommand=self.vsb.set)
        self.f_body = tkfont.Font(family=F_FAMILY, size=10)
        self.f_body_b = tkfont.Font(family=F_FAMILY, size=10, weight='bold')
        self.f_name = tkfont.Font(family=F_FAMILY, size=10, weight='bold')
        self.f_small = tkfont.Font(family=F_FAMILY, size=8)
        self.f_letter = tkfont.Font(family=F_FAMILY, size=12, weight='bold')
        self.f_plan_h = tkfont.Font(family=F_FAMILY, size=9, weight='bold')
        self._last_w = 0
        self.bind('<Configure>', self._on_configure)
        self.bind('<MouseWheel>', self._on_wheel)
        self._re_after = None

    def _on_wheel(self, e):
        self.yview_scroll(int(-e.delta / 120), 'units')

    def _on_configure(self, e):
        if abs(e.width - self._last_w) > 14:
            self._last_w = e.width
            if self._re_after:
                try:
                    self.after_cancel(self._re_after)
                except Exception:
                    pass
            self._re_after = self.after(80, self.render)

    def _wrap(self, text, font, width):
        out = []
        for para in (text or '').replace('\r\n', '\n').split('\n'):
            if not para:
                out.append('')
                continue
            cur = ''
            wcur = 0.0
            for ch in para:
                cw = font.measure(ch)
                if wcur + cw > width and cur:
                    out.append(cur)
                    cur = ch
                    wcur = cw
                else:
                    cur += ch
                    wcur += cw
            out.append(cur)
        return out or ['']

    def _line_h(self, font):
        return font.metrics('linespace') + 5

    def render(self):
        try:
            w = self.winfo_width()
        except Exception:
            w = 900
        if w < 100:
            w = 900
        self.delete('all')
        msgs = self.app._thread()[-80:]
        y = 14
        left = 22
        if not msgs:
            self.create_text(w / 2, 120, text='这里还没有消息。在下面输入框发一句话，或点左边成员开始私聊。',
                             fill=C_FAINT, font=(F_FAMILY, 10), justify='center', width=w - 120)
            self.configure(scrollregion=(0, 0, w, 300))
            return

        for msg in msgs:
            role = msg.get('role')
            t = msg.get('t', '')
            text = msg.get('text', '') or ''

            if role == 'user':
                maxw = min(600, w - 150)
                lines = self._wrap(text, self.f_body, maxw)
                tw = max([self.f_body.measure(l) for l in lines] + [40])
                bw = min(maxw, tw) + 30
                x2 = w - 22
                x1 = x2 - bw
                self.create_text(x2 - 4, y, text='你 · ' + t, anchor='ne', fill='#7fa1ff', font=self.f_small)
                top = y + 18
                lh = self._line_h(self.f_body)
                bottom = top + len(lines) * lh + 14
                round_rect(self, x1, top, x2, bottom, 14, fill=C_USER_BUBBLE, outline='')
                self.create_text(x1 + 15, top + 8, text='\n'.join(lines), anchor='nw', fill='#ffffff',
                                 font=self.f_body, justify='left')
                y = bottom + 16

            elif role == 'member':
                mid = msg.get('id', '')
                m = self.app.member_map.get(mid, {'name': mid, 'color': C_ACCENT})
                ax, ay = left + 16, y + 16
                self.create_oval(ax - 15, ay - 15, ax + 15, ay + 15, fill=m['color'], outline='')
                self.create_text(ax, ay, text=initial_of(m['name']), fill='#0b0e14' if m['color'] in ('#cbd5e1', '#93c5fd', '#60c5ff', '#94a3b8', '#a78bfa', '#60a5fa') else '#ffffff', font=self.f_letter)
                tx = left + 44
                self.create_text(tx, y, text=m['name'], anchor='nw', fill=m['color'], font=self.f_name)
                nw = self.f_name.measure(m['name'])
                self.create_text(tx + nw + 10, y + 3, text=t, anchor='nw', fill=C_FAINT, font=self.f_small)
                maxw = min(640, w - tx - 60)
                lines = self._wrap(text, self.f_body, maxw)
                tw = max([self.f_body.measure(l) for l in lines] + [30])
                bw = min(maxw, tw) + 30
                top = y + 26
                lh = self._line_h(self.f_body)
                bottom = top + len(lines) * lh + 14
                round_rect(self, tx, top, tx + bw, bottom, 14, fill=C_CARD, outline=C_BORDER2)
                self.create_text(tx + 15, top + 8, text='\n'.join(lines), anchor='nw', fill=C_TEXT,
                                 font=self.f_body, justify='left')
                y = bottom + 16

            elif role == 'plan':
                maxw = min(700, w - 130)
                lines = self._wrap(text, self.f_plan_h, maxw)
                tw = max([self.f_plan_h.measure(l) for l in lines] + [200])
                bw = min(maxw, tw) + 44
                x1 = max(20, (w - bw) // 2)
                x2 = x1 + bw
                lh = self._line_h(self.f_plan_h)
                top = y + 22
                bottom = top + 34 + len(lines) * lh + 14
                round_rect(self, x1, top, x2, bottom, 14, fill='#141a26', outline='#33415c')
                round_rect(self, x1, top + 10, x1 + 4, bottom - 10, 2, fill=C_AMBER, outline='')
                self.create_text(x1 + 18, top + 10, text='分工  ·  由 %s  ·  %s' % (msg.get('by', '调度'), t),
                                 anchor='nw', fill=C_AMBER, font=self.f_small)
                self.create_text(x1 + 18, top + 32, text='\n'.join(lines), anchor='nw', fill='#dfe6f3',
                                 font=self.f_plan_h, justify='left')
                y = bottom + 16

            else:  # sys
                maxw = min(680, w - 160)
                lines = self._wrap(text, self.f_small, maxw)
                tw = max([self.f_small.measure(l) for l in lines] + [60])
                bw = min(maxw, tw) + 28
                x1 = (w - bw) // 2
                top = y
                lh = self._line_h(self.f_small)
                bottom = top + len(lines) * lh + 14
                round_rect(self, x1, top, x1 + bw, bottom, 12, fill='#121722', outline='#1e2635')
                self.create_text(x1 + 14, top + 7, text='\n'.join(lines), anchor='nw', fill=C_MUTED,
                                 font=self.f_small, justify='left')
                y = bottom + 14

        self.configure(scrollregion=(0, 0, w, y + 12))
        try:
            self.yview_moveto(1.0)
        except Exception:
            pass


# --------------------------------------------------------------------------
# 开机动画
# --------------------------------------------------------------------------
class Splash(tk.Toplevel):
    W, H = 620, 400

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.overrideredirect(True)
        self.configure(bg=C_BG)
        try:
            self.attributes('-alpha', 1.0)
            self.attributes('-topmost', True)
        except Exception:
            pass
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x = (sw - self.W) // 2
        y = (sh - self.H) // 2 - 30
        self.geometry('%dx%d+%d+%d' % (self.W, self.H, x, y))

        self.cv = tk.Canvas(self, width=self.W, height=self.H, highlightthickness=0, bd=0, bg=C_BG)
        self.cv.pack(fill='both', expand=True)
        self._static_bg()

        self.f_title = tkfont.Font(family=F_FAMILY, size=22, weight='bold')
        self.f_sub = tkfont.Font(family=F_FAMILY, size=10)
        self.f_small = tkfont.Font(family=F_FAMILY, size=9)
        self.f_tag = tkfont.Font(family='Consolas', size=9, weight='bold')

        self.cv.create_text(self.W / 2, 88, text='A I   G R O U P   C H A T   W O R K B E N C H',
                            fill='#6f8bd6', font=self.f_tag)
        self.cv.create_text(self.W / 2, 132, text='AI 群聊工作台', fill='#f5f8ff', font=self.f_title)
        self.cv.create_text(self.W / 2, 168, text='10 位 AI 成员 · 各自独立私聊框 · 大群自主分工', fill=C_MUTED, font=self.f_sub)

        # progress bar geometry
        self.bar_x1, self.bar_x2, self.bar_y = 150, self.W - 150, 336
        self.status_y = 306

        # members for orbit dots
        self.member_cols = [m['color'] for m in app.members]
        self.member_names = [m['name'] for m in app.members]

        self.t0 = time.time()
        self.DUR = 2.3
        self.alpha = 1.0
        self._fading = False
        self.ready = False
        self.cv.bind('<Button-1>', lambda e: self.finish())
        self.update_idletasks()
        self._tick()

    def _static_bg(self):
        cv = self.cv
        W, H = self.W, self.H
        for yy in range(H):
            tt = yy / float(H)
            col = hexmix('#0a0d15', '#131b2e', tt)
            cv.create_line(0, yy, W, yy, fill=col)
        # subtle vignette dots
        for gx in range(30, W, 46):
            for gy in range(26, H, 46):
                cv.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill='#1a2338', outline='')

    def _tick(self):
        if self._fading:
            self.alpha -= 0.09
            if self.alpha <= 0.04:
                self.finish()
                return
            try:
                self.attributes('-alpha', max(self.alpha, 0.02))
            except Exception:
                pass
            self.after(22, self._tick)
            return
        el = time.time() - self.t0
        tt = min(1.0, el / self.DUR)
        ease = 1 - (1 - tt) ** 3
        self._draw_dynamic(el, ease)
        if el >= self.DUR and self.ready:
            self._fading = True
            self.after(22, self._tick)
        else:
            self.after(26, self._tick)

    def _draw_dynamic(self, el, ease):
        cv = self.cv
        cv.delete('dyn')
        cx, cy = self.W / 2, 240
        # orbit rings
        for r, col in ((96, '#1e2a45'), (66, '#243456')):
            cv.create_oval(cx - r, cy - r * 0.62, cx + r, cy + r * 0.62, outline=col, width=1, tags='dyn')
        # center logo plate
        cv.create_oval(cx - 40, cy - 40, cx + 40, cy + 40, fill='#16203a', outline='#39508a', width=2, tags='dyn')
        pulse = 1 + 0.03 * math.sin(el * 5)
        cv.create_oval(cx - 27 * pulse, cy - 27 * pulse, cx + 27 * pulse, cy + 27 * pulse,
                       fill='#243a72', outline='', tags='dyn')
        cv.create_text(cx, cy, text='AI', fill='#cfe0ff', font=(F_FAMILY, 15, 'bold'), tags='dyn')
        # orbiting member dots
        n = len(self.member_cols)
        for i, col in enumerate(self.member_cols):
            ang = el * 1.25 + i * 2 * math.pi / n
            rx, ry = 96, 60
            px = cx + rx * math.cos(ang)
            py = cy + ry * math.sin(ang)
            front = math.sin(ang) >= 0
            r = 7 if front else 5
            # trailing glow
            if front:
                cv.create_oval(px - r - 3, py - r - 3, px + r + 3, py + r + 3,
                               fill=hexmix(col, '#0a0d15', 0.55), outline='', tags='dyn')
            cv.create_oval(px - r, py - r, px + r, py + r, fill=col, outline='', tags='dyn')
        # progress bar
        bx1, bx2, by = self.bar_x1, self.bar_x2, self.bar_y
        round_rect(cv, bx1, by, bx2, by + 6, 3, fill='#1a2233', outline='', tags='dyn')
        fw = (bx2 - bx1) * ease
        if fw > 8:
            round_rect(cv, bx1, by, bx1 + fw, by + 6, 3, fill=hexmix(C_ACCENT, C_ACCENT2, ease), outline='', tags='dyn')
            cv.create_oval(bx1 + fw - 4, by - 2, bx1 + fw + 4, by + 8, fill='#c7d7ff', outline='', tags='dyn')
        # status text: cycle member names
        stage = min(n - 1, int(ease * n * 1.04))
        name = self.member_names[stage]
        col = self.member_cols[stage]
        st = '正在唤醒  %s  …  %d%%' % (name, int(ease * 100))
        cv.create_text(self.W / 2, self.status_y, text=st, fill='#9fb3d9', font=self.f_small, tags='dyn')
        # count pills of online
        yy = 368
        cv.create_text(self.W / 2, yy, text='Press anywhere to skip', fill='#3c4a63', font=('Consolas', 8), tags='dyn')
        # small colored ticks of members at bottom
        for i in range(n):
            px = self.W / 2 - (n - 1) * 9 + i * 18
            on = i <= stage
            cv.create_oval(px - 3, 380, px + 3, 386, fill=(self.member_cols[i] if on else '#232c40'), outline='', tags='dyn')

    def finish(self):
        try:
            self.destroy()
        except Exception:
            pass
        try:
            self.app.deiconify()
            self.app.lift()
            self.app.focus_force()
            try:
                self.app.input.focus_set()
            except Exception:
                pass
        except Exception:
            pass


# --------------------------------------------------------------------------
# 设置对话框（暗色）
# --------------------------------------------------------------------------
class SettingsDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title('模型设置 · 给每位 AI 成员接上模型')
        self.configure(bg=C_BG)
        self.geometry('960x640')
        self.transient(app)

        left = tk.Frame(self, bg=C_PANEL)
        left.pack(side='left', fill='y')
        tk.Label(left, text='成员', font=(F_FAMILY, 11, 'bold'), bg=C_PANEL, fg=C_TEXT).pack(anchor='w', padx=16, pady=(14, 6))
        self.lst = tk.Listbox(left, width=28, bg=C_PANEL, fg=C_TEXT, selectbackground='#22304d',
                              selectforeground='#fff', relief='flat', highlightthickness=0, bd=0,
                              font=(F_FAMILY, 11), activestyle='none')
        self.lst.pack(fill='both', expand=True, padx=8, pady=4)
        self.lst.bind('<<ListboxSelect>>', self._on_pick)
        tk.Label(left, text='● 已接入    ○ 未接入', font=(F_FAMILY, 8), bg=C_PANEL, fg=C_FAINT).pack(anchor='w', padx=16, pady=10)

        right = tk.Frame(self, bg=C_BG)
        right.pack(side='left', fill='both', expand=True, padx=18, pady=12)
        self.lbl_who = tk.Label(right, text='', font=(F_FAMILY, 13, 'bold'), bg=C_BG, fg=C_TEXT)
        self.lbl_who.pack(anchor='w')
        self.lbl_role = tk.Label(right, text='', font=(F_FAMILY, 9), bg=C_BG, fg=C_MUTED, wraplength=620, justify='left')
        self.lbl_role.pack(anchor='w', pady=(2, 10))

        form = tk.Frame(right, bg=C_BG)
        form.pack(fill='x')

        def lab(txt):
            return tk.Label(form, text=txt, font=(F_FAMILY, 10), bg=C_BG, fg='#b9c4d8')

        self.v_provider = tk.StringVar()
        self.v_base = tk.StringVar()
        self.v_model = tk.StringVar()
        self.v_key = tk.StringVar()

        lab('供应商类型').grid(row=0, column=0, sticky='w', pady=6)
        self.cb = ttk.Combobox(form, textvariable=self.v_provider, values=['openai', 'anthropic', 'ollama', 'codex', 'none'],
                               state='readonly', width=56, font=(F_FAMILY, 10))
        self.cb.grid(row=0, column=1, sticky='w', padx=10, pady=6)

        def entry(row, var, show=None):
            e = tk.Entry(form, textvariable=var, width=60, show=(show or ''), bg='#0f141d', fg=C_TEXT,
                         insertbackground='#ffffff', relief='flat', highlightthickness=1,
                         highlightbackground=C_BORDER2, highlightcolor=C_ACCENT, font=(F_FAMILY, 10))
            e.grid(row=row, column=1, sticky='w', padx=10, pady=6, ipady=4)
            return e

        lab('Base URL').grid(row=1, column=0, sticky='w', pady=6)
        entry(1, self.v_base)
        lab('模型名 model').grid(row=2, column=0, sticky='w', pady=6)
        entry(2, self.v_model)
        lab('API Key').grid(row=3, column=0, sticky='w', pady=6)
        entry(3, self.v_key, show='•')

        tip = 'openai = OpenAI 兼容接口（OpenAI / DeepSeek / 通义 / Kimi / 智谱 / 豆包 / Gemini / Grok / Ollama 都行）\n' \
              'anthropic = Claude 官方 Messages 接口    ollama = 本地 Ollama（http://127.0.0.1:11434/v1，无需 Key）\n' \
              'codex = 本机 Codex CLI（需先 codex login）    none = 不接入'
        tk.Label(right, text=tip, font=(F_FAMILY, 8), bg=C_BG, fg=C_FAINT, justify='left').pack(anchor='w', pady=(6, 4))

        bar = tk.Frame(right, bg=C_BG)
        bar.pack(fill='x', pady=8)
        self._btn(bar, '保存此成员', self._save_one, primary=True)
        self._btn(bar, '测试连接', self._test)
        self._btn(bar, '从 Cherry Studio 导入全部 Key', self._import_cherry)
        self._btn(bar, '关闭', self.destroy).pack(side='right')

        self.lbl_test = tk.Label(right, text='', font=(F_FAMILY, 10), bg=C_BG, fg='#c8d2e4', wraplength=640, justify='left')
        self.lbl_test.pack(anchor='w', pady=(6, 0))
        tk.Label(right, text='保存后左侧成员状态点 ●/○ 会即时更新；「测试连接」会真实调用一次模型（可能耗时数秒）。',
                 font=(F_FAMILY, 8), bg=C_BG, fg=C_FAINT).pack(anchor='w', pady=(10, 0))

        self._fill_list()
        self.lst.selection_set(0)
        self._on_pick()

    def _btn(self, parent, text, cmd, primary=False):
        b = tk.Button(parent, text=text, command=cmd, font=(F_FAMILY, 10), relief='flat', bd=0,
                      bg=(C_ACCENT if primary else '#1b2333'),
                      fg=('#ffffff' if primary else C_TEXT),
                      activebackground=('#4f7df0' if primary else '#26324a'), activeforeground='#fff',
                      padx=14, pady=6, cursor='hand2', highlightthickness=0)
        b.pack(side='left', padx=(0, 8))
        return b

    def _fill_list(self):
        self.lst.delete(0, 'end')
        for i, m in enumerate(self.app.members):
            dot = '●' if is_configured(self.app._cfg(m['id'])) else '○'
            self.lst.insert('end', '%s   %s' % (m['name'], dot))
            self.lst.itemconfig(i, fg=m['color'])
        # reset selection to current
        try:
            sel = self.lst.curselection()
            if sel:
                self.lst.selection_set(sel[0])
        except Exception:
            pass

    def _cur_idx(self):
        sel = self.lst.curselection()
        return sel[0] if sel else 0

    def _on_pick(self, event=None):
        idx = self._cur_idx()
        if idx >= len(self.app.members):
            idx = 0
        m = self.app.members[idx]
        self.lbl_who.config(text=m['name'] + '（' + m['vendor'] + '）')
        self.lbl_role.config(text='人设：' + m['persona'][:140] + '…')
        self.v_provider.set(m.get('provider', 'none'))
        self.v_base.set(m.get('base_url', ''))
        self.v_model.set(m.get('model', ''))
        self.v_key.set(m.get('api_key', ''))
        self.lbl_test.config(text='')

    def _save_one(self):
        idx = self._cur_idx()
        m = self.app.members[idx]
        m['provider'] = self.v_provider.get().strip() or 'none'
        m['base_url'] = self.v_base.get().strip()
        m['model'] = self.v_model.get().strip()
        m['api_key'] = self.v_key.get().strip()
        self.app._save_settings()
        self.lst.selection_set(idx)
        self._fill_list()
        self.lst.selection_set(idx)
        self.app._settings_changed()
        self.lbl_test.config(text='已保存 %s 的配置。' % m['name'], fg='#c8d2e4')

    def _test(self):
        self._save_one()
        idx = self._cur_idx()
        m = self.app.members[idx]
        cfg = self.app._cfg(m['id'])
        self.lbl_test.config(text='测试中…', fg='#c8d2e4')

        def work():
            ok, out = call_model(cfg, [{'role': 'user', 'content': '只回复两个字：在吗'}], timeout=45)

            def show():
                if ok:
                    self.lbl_test.config(text='✅ 连接成功：' + out[:80].replace('\n', ' '), fg=C_GREEN)
                else:
                    self.lbl_test.config(text='❌ 失败：' + out[:200], fg=C_RED)
            self.after(0, show)
        threading.Thread(target=work, daemon=True).start()

    def _import_cherry(self):
        found = import_from_cherry()
        if not found:
            messagebox.showinfo('导入', 'Cherry Studio 里没有找到可导入的 Key（%s）。' % CHERRY_DB, parent=self)
            return
        n = 0
        for mid, cfg in found.items():
            if mid not in self.app.member_map:
                continue
            m = self.app.member_map[mid]
            if not is_configured(self.app._cfg(mid)):
                for k in ('api_key', 'base_url', 'model'):
                    if cfg.get(k):
                        m[k] = cfg[k]
                if 'anthropic' in (m.get('base_url') or ''):
                    m['provider'] = 'anthropic'
                n += 1
        self.app._save_settings()
        self._fill_list()
        self.app._settings_changed()
        self.lbl_test.config(text='已从 Cherry Studio 导入 %d 个成员的配置（%s），可逐个点「测试连接」验证。' % (n, '、'.join(self.app.member_map[k]['name'] for k in found)), fg='#c8d2e4')
        if n == 0:
            self.lbl_test.config(text='Cherry Studio 里的成员都已配置过，未覆盖。', fg='#c8d2e4')


# --------------------------------------------------------------------------
# 主应用
# --------------------------------------------------------------------------
class GroupChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('AI 群聊工作台')
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w = min(1240, sw - 60)
        h = min(820, sh - 110)
        x = max(8, (sw - w) // 2)
        y = max(8, (sh - h) // 2 - 20)
        self.geometry('%dx%d+%d+%d' % (w, h, x, y))
        self.minsize(1020, 660)
        self.configure(bg=C_BG)

        self.members = [dict(m) for m in DEFAULT_MEMBERS]
        self.member_map = {m['id']: m for m in self.members}
        self.settings = load_json(SETTINGS_JSON, {})
        self.chats = load_json(CHATS_JSON, {'group': [], 'private': {}})
        if 'group' not in self.chats:
            self.chats['group'] = []
        if 'private' not in self.chats:
            self.chats['private'] = {}
        for m in self.members:
            self.chats['private'].setdefault(m['id'], [])
        self.current = 'group'
        self.busy = False
        self.auto_dispatch = tk.BooleanVar(value=True)

        self._apply_settings_to_members()
        self.ui_ready = False

    def _build_all(self):
        """较重的界面构建（字体/画布/成员列表），放在开机动画显示之后调用。"""
        self._init_styles()
        self._build_ui()
        self._select_thread('group')
        self.ui_ready = True
        try:
            self.input.focus_set()
        except Exception:
            pass

    # ---------------- settings ----------------
    def _apply_settings_to_members(self):
        sm = self.settings.get('members', {})
        for m in self.members:
            sv = sm.get(m['id'])
            if sv:
                for k in ('provider', 'base_url', 'model', 'api_key'):
                    if k in sv:
                        m[k] = sv[k]

    def _save_settings(self):
        self.settings['members'] = {
            m['id']: {k: m.get(k, '') for k in ('provider', 'base_url', 'model', 'api_key')}
            for m in self.members
        }
        save_json(SETTINGS_JSON, self.settings)

    def _save_chats(self):
        save_json(CHATS_JSON, self.chats)

    def _cfg(self, mid):
        m = self.member_map[mid]
        api_key = m.get('api_key', '')
        model = m.get('model', '')
        env_key = ENV_KEYS.get(mid, '')
        if not (api_key or '').strip() and env_key and os.environ.get(env_key):
            api_key = os.environ.get(env_key)
        env_prefix = {'gpt': 'OPENAI', 'claude': 'ANTHROPIC', 'gemini': 'GEMINI', 'grok': 'XAI',
                      'deepseek': 'DEEPSEEK', 'qwen': 'DASHSCOPE', 'kimi': 'MOONSHOT',
                      'glm': 'ZHIPU', 'doubao': 'ARK', 'ollama': 'OLLAMA'}.get(mid, '')
        if not (model or '').strip():
            model = os.environ.get('AIGC_MODEL_' + mid.upper(), '') or (os.environ.get(env_prefix + '_MODEL', '') if env_prefix else '')
        return {'provider': m.get('provider', 'none'), 'base_url': m.get('base_url', ''),
                'model': model, 'api_key': api_key}

    # ---------------- styles (ttk for scrollbar & combobox) ----------------
    def _init_styles(self):
        st = ttk.Style(self)
        try:
            st.theme_use('clam')
        except Exception:
            pass
        st.configure('TScrollbar', background='#1a2231', troughcolor=C_BG, bordercolor=C_BG,
                     arrowcolor='#6f7d95', lightcolor='#1a2231', darkcolor='#1a2231', relief='flat')
        st.map('TScrollbar', background=[('active', '#27344c')])
        st.configure('TCombobox', fieldbackground='#0f141d', background='#1b2333', foreground=C_TEXT,
                     arrowcolor=C_TEXT, bordercolor=C_BORDER2, lightcolor=C_BORDER2, darkcolor=C_BORDER2,
                     selectbackground='#22304d', selectforeground='#ffffff')
        self.option_add('*TCombobox*Listbox.background', '#111722')
        self.option_add('*TCombobox*Listbox.foreground', C_TEXT)
        self.option_add('*TCombobox*Listbox.selectBackground', '#2a3b5e')
        self.option_add('*TCombobox*Listbox.selectForeground', '#ffffff')

    # ---------------- UI ----------------
    def _build_ui(self):
        # sidebar container
        left_wrap = tk.Frame(self, bg=C_PANEL, width=296)
        left_wrap.pack(side='left', fill='y')
        left_wrap.pack_propagate(False)

        head = tk.Frame(left_wrap, bg=C_PANEL)
        head.pack(fill='x', padx=16, pady=(14, 2))
        tk.Label(head, text='AI 群聊工作台', font=(F_FAMILY, 15, 'bold'), bg=C_PANEL, fg='#f2f6ff').pack(anchor='w')
        tk.Label(left_wrap, text='每个 AI 是一个“人”，点开看各自的聊天框', font=(F_FAMILY, 8),
                 bg=C_PANEL, fg=C_FAINT, wraplength=262, justify='left').pack(anchor='w', padx=16, pady=(0, 6))

        self.side = SideBar(left_wrap, self, width=296)
        self.side.pack(fill='both', expand=True, padx=0, pady=0)

        foot = tk.Frame(left_wrap, bg=C_PANEL)
        foot.pack(fill='x', padx=12, pady=(4, 10))
        PillButton(foot, '模型设置', self._open_settings, width=118, height=34, bg='#223055',
                   font=(F_FAMILY, 10, 'bold'), parent_bg=C_PANEL).pack(side='left')
        PillButton(foot, '清空当前', self._clear_current, width=92, height=34, bg='#1a2130',
                   font=(F_FAMILY, 9), parent_bg=C_PANEL).pack(side='left', padx=6)
        tk.Label(left_wrap, text='密钥只存本机 data\\settings.json', font=(F_FAMILY, 8),
                 bg=C_PANEL, fg='#3f4a5e').pack(anchor='w', padx=16, pady=(0, 8))

        # right area
        right = tk.Frame(self, bg=C_BG)
        right.pack(side='left', fill='both', expand=True)

        # header
        hd = tk.Frame(right, bg=C_BG, height=72)
        hd.pack(fill='x')
        hd.pack_propagate(False)
        self.avatar = tk.Canvas(hd, width=46, height=46, bg=C_BG, highlightthickness=0, bd=0)
        self.avatar.pack(side='left', padx=(18, 10), pady=13)
        tbox = tk.Frame(hd, bg=C_BG)
        tbox.pack(side='left', pady=12)
        self.lbl_title = tk.Label(tbox, text='', font=(F_FAMILY, 13, 'bold'), bg=C_BG, fg='#f2f6ff')
        self.lbl_title.pack(anchor='w')
        self.lbl_sub = tk.Label(tbox, text='', font=(F_FAMILY, 9), bg=C_BG, fg=C_MUTED)
        self.lbl_sub.pack(anchor='w')
        self.lbl_status = tk.Label(hd, text='', font=(F_FAMILY, 9), bg=C_BG, fg=C_MUTED)
        self.lbl_status.pack(side='right', padx=20)

        # chat area
        chart_wrap = tk.Frame(right, bg=C_BG)
        chart_wrap.pack(fill='both', expand=True, padx=(12, 0), pady=(0, 0))
        self.chat = ChatView(chart_wrap, self)
        self.chat.pack(side='left', fill='both', expand=True)
        self.chat.vsb.pack(side='right', fill='y')
        self.chat.bind('<Button-1>', lambda e: self.input.focus_set())

        # divider
        tk.Frame(right, bg='#161c28', height=1).pack(fill='x', padx=14)

        # input bar
        inp_wrap = tk.Frame(right, bg=C_BG)
        inp_wrap.pack(fill='x', padx=14, pady=(10, 12))
        box = tk.Frame(inp_wrap, bg=C_PANEL2, highlightthickness=1, highlightbackground='#222c3e',
                       highlightcolor='#3a55a0')
        box.pack(fill='x')
        self.input = tk.Text(box, height=2, font=(F_FAMILY, 10), wrap='word', bg=C_PANEL2, fg=C_TEXT,
                             insertbackground='#ffffff', relief='flat', bd=0, highlightthickness=0, padx=12, pady=8)
        self.input.pack(fill='x')
        self.input.bind('<Return>', self._on_return)
        self.input.bind('<KeyRelease>', self._on_input_change)

        fbar = tk.Frame(box, bg=C_PANEL2)
        fbar.pack(fill='x', padx=10, pady=(0, 8))
        self.sw = ToggleSwitch(fbar, self.auto_dispatch, command=None, bg=C_PANEL2)
        self.sw.pack(side='left', pady=2)
        tk.Label(fbar, text='大群指令自动分工（你们自己分辨谁做什么）', font=(F_FAMILY, 9),
                 bg=C_PANEL2, fg='#9aa6bb').pack(side='left', padx=8)
        self.btn_send = PillButton(fbar, '发送  ➤', self._on_send, width=104, height=32, bg=C_ACCENT,
                                   font=(F_FAMILY, 10, 'bold'), parent_bg=C_PANEL2)
        self.btn_send.pack(side='right')
        tk.Label(fbar, text='Enter 发送 · Shift+Enter 换行 · @名字 点名', font=(F_FAMILY, 8),
                 bg=C_PANEL2, fg='#55607a').pack(side='right', padx=8)

    # ---------------- sidebar & header ----------------
    def _select_thread(self, tid):
        self.current = tid
        self.side.set_selected(tid)
        self._update_title()
        self.chat.render()
        try:
            self.input.focus_set()
        except Exception:
            pass

    def _update_title(self):
        av = self.avatar
        av.delete('all')
        if self.current == 'group':
            self.lbl_title.config(text=GROUP_TITLE)
            n_on = sum(1 for m in self.members if is_configured(self._cfg(m['id'])))
            self.lbl_sub.config(text='%d 位 AI 成员 · %d 人已接入模型 · 点左边成员可看他的私聊框' % (len(self.members), n_on))
            av.create_oval(3, 3, 43, 43, fill='#2a3b6b', outline=C_ACCENT, width=1)
            av.create_text(23, 23, text='群', fill='#dbe5ff', font=(F_FAMILY, 13, 'bold'))
            self.btn_send.set_text('发送  ➤')
        else:
            m = self.member_map[self.current]
            cfg = self._cfg(m['id'])
            state = '已接入模型' if is_configured(cfg) else '未接入模型'
            self.lbl_title.config(text=m['name'])
            self.lbl_sub.config(text='%s · %s · %s · 这是你和他的私聊框' % (m['vendor'], m['role'], state))
            av.create_oval(3, 3, 43, 43, fill=m['color'], outline='')
            av.create_text(23, 23, text=initial_of(m['name']), fill=('#0b0e14' if m['color'] in ('#cbd5e1', '#93c5fd', '#60c5ff', '#94a3b8', '#a78bfa', '#60a5fa') else '#ffffff'), font=(F_FAMILY, 14, 'bold'))
            self.btn_send.set_text('私聊发送')
        self._update_status()

    def _update_status(self):
        n_on = sum(1 for m in self.members if is_configured(self._cfg(m['id'])))
        txt = '在线模型 %d/%d  ·  %s' % (n_on, len(self.members), '调度官协作' if n_on else '离线规则调度')
        if self.busy:
            txt = '思考中…  ·  ' + txt
        self.lbl_status.config(text=txt)

    def _settings_changed(self):
        self.side.redraw()
        self._update_title()

    # ---------------- chat helpers ----------------
    def _thread(self, tid=None):
        tid = tid or self.current
        if tid == 'group':
            return self.chats['group']
        return self.chats['private'].get(tid, [])

    def _append_msg(self, tid, msg):
        th = self._thread(tid)
        th.append(msg)
        if len(th) > 400:
            del th[:len(th) - 400]
        save_json(CHATS_JSON, self.chats)

    def _ui_append(self, tid, msg):
        self._append_msg(tid, msg)
        if self.current == tid:
            self.chat.render()

    # ---------------- input & send ----------------
    def _on_input_change(self, e=None):
        pass

    def _on_return(self, event):
        if event.state & 0x1:
            return None
        self._on_send()
        return 'break'

    def _on_send(self):
        if self.busy:
            return
        text = self.input.get('1.0', 'end').strip()
        if not text:
            return
        self.input.delete('1.0', 'end')
        self._append_msg(self.current, {'role': 'user', 't': now_str(), 'text': text})
        if self.current == 'group':
            self.chat.render()
        else:
            self.chat.render()
        self.busy = True
        self.btn_send.set_enabled(False)
        self._update_status()
        if self.current == 'group':
            pending = self._pending_group = []
            threading.Thread(target=self._group_worker, args=(text,), daemon=True).start()
        else:
            threading.Thread(target=self._private_worker, args=(self.current, text), daemon=True).start()

    def _finish(self):
        def _f():
            self.busy = False
            self.btn_send.set_enabled(True)
            self._update_status()
        self.after(0, _f)

    # ---------------- group flow ----------------
    def _parse_mentions(self, text):
        targets = []
        low = text.lower().replace(' ', '')
        for m in self.members:
            names = [m['name'].lower(), m['id'].lower(), m['vendor'].lower()]
            for n in names:
                if ('@' + n.replace(' ', '')) in low:
                    targets.append(m['id'])
                    break
        return targets

    def _rule_plan(self, text):
        low = text.lower()
        scored = []
        for m in self.members:
            s = sum(1 for kw in m.get('caps', []) if kw.lower() in low)
            if s > 0:
                scored.append((s, m['id']))
        scored.sort(reverse=True)
        if scored:
            picks = [x[1] for x in scored[:3]]
        elif len(text) <= 12:
            picks = ['doubao']
        else:
            picks = ['claude', 'gpt']
        return [(pid, '从你的专长（%s）出发，处理用户的这条群指令：%s' % (self.member_map[pid]['role'], text)) for pid in picks]

    def _model_plan(self, text, online_ids):
        pref = ['glm', 'gpt', 'claude', 'deepseek', 'qwen', 'kimi', 'gemini', 'doubao', 'grok', 'ollama']
        disp = next((p for p in pref if p in online_ids), online_ids[0])
        roster = '\n'.join('id=%s | %s | 专长:%s | %s' % (
            m['id'], m['name'], m['role'], ('在线' if m['id'] in online_ids else '离线')) for m in self.members)
        sys_prompt = ('你是 AI 群聊的调度官。根据用户指令，把工作拆成 1-3 份分给群里最合适的成员（优先在线成员）。\n'
                      '成员名单：\n' + roster + '\n'
                      '只输出 JSON（不要解释、不要 markdown 代码块），格式：\n'
                      '{"assignments":[{"id":"成员id","task":"分给他的具体任务"}]}')
        ok, out = call_model(self._cfg(disp), [{'role': 'system', 'content': sys_prompt},
                                               {'role': 'user', 'content': text}], timeout=90)
        if not ok:
            return False, None, out
        try:
            s = out.find('{')
            e = out.rfind('}')
            if s < 0 or e < 0:
                raise ValueError('no json')
            obj = json.loads(out[s:e + 1])
            arr = obj.get('assignments') or obj.get('tasks') or []
            plan = []
            for it in arr:
                mid = str(it.get('id', '')).strip()
                if mid in self.member_map:
                    task = str(it.get('task', '') or text)[:300]
                    if mid not in [p[0] for p in plan]:
                        plan.append((mid, task))
            if not plan:
                raise ValueError('empty plan')
            return True, (disp, plan), ''
        except Exception as ex:
            return False, None, '调度官输出无法解析（%s）' % ex

    def _group_worker(self, text):
        try:
            mentions = self._parse_mentions(text)
            online = [m['id'] for m in self.members if is_configured(self._cfg(m['id']))]
            if mentions:
                plan = [(mid, '用户点名你回答：%s' % text) for mid in mentions]
                by = '点名'
                note = ''
            elif self.auto_dispatch.get() and online:
                ok, res, err = self._model_plan(text, online)
                if ok:
                    disp, plan = res
                    by = '调度官 ' + self.member_map[disp]['name']
                    note = ''
                else:
                    plan = self._rule_plan(text)
                    by = '规则调度'
                    note = '调度官调用失败（%s），已改用离线规则分工。' % err
            else:
                plan = self._rule_plan(text)
                by = '规则调度'
                note = ''
                if not online:
                    note = '目前还没有任何成员接入模型（点左下角「模型设置」填 API Key，或接本地 Ollama）。以下为按规则的预分工。'
            lines = ['@%s  →  %s' % (self.member_map[mid]['name'], task) for mid, task in plan]
            body = '\n'.join(lines)
            if note:
                body = '⚠️ ' + note + '\n' + body
            self.after(0, self._ui_append, 'group', {'role': 'plan', 'by': by, 't': now_str(), 'text': body})

            ctx_lines = []
            for msg in self.chats['group'][-14:]:
                if msg.get('role') == 'user':
                    ctx_lines.append('用户：' + msg.get('text', '')[:300])
                elif msg.get('role') == 'member':
                    nm = self.member_map.get(msg.get('id'), {}).get('name', '?')
                    ctx_lines.append('%s：%s' % (nm, msg.get('text', '')[:300]))
            ctx = '\n'.join(ctx_lines)[-2600:]

            for mid, task in plan:
                m = self.member_map[mid]
                self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '【大群任务 · %s】%s' % (now_str(), task)})
                cfg = self._cfg(mid)
                if not is_configured(cfg):
                    self.after(0, self._ui_append, 'group', {'role': 'sys', 't': now_str(),
                                                              'text': '⚠️ @%s 还没接入模型，无法回答（点左下角「模型设置」配置后自动生效）' % m['name']})
                    self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '⚠️ 未接入模型，任务已记录但无法生成回复。'})
                    continue
                msgs = [{'role': 'system', 'content': m['persona'] + '\n你是这个 AI 群聊群成员，现在用户在大群发了指令并分派了任务给你，请直接给出你的公开回复（简洁、有干货，不要复述分工）。'},
                        {'role': 'user', 'content': '【大群最近消息】\n' + ctx + '\n\n【分给你的任务】\n' + task}]
                ok, out = call_model(cfg, msgs, timeout=150)
                if ok:
                    self.after(0, self._ui_append, 'group', {'role': 'member', 'id': mid, 't': now_str(), 'text': out})
                    self.after(0, self._ui_append, mid, {'role': 'member', 'id': mid, 't': now_str(), 'text': '【在大群回复】\n' + out})
                else:
                    self.after(0, self._ui_append, 'group', {'role': 'sys', 't': now_str(), 'text': '⚠️ @%s 调用失败：%s' % (m['name'], out)})
                    self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '⚠️ 调用失败：%s' % out})
            self._finish()
        except Exception as e:
            log('group_worker error: %r' % e)
            self.after(0, self._ui_append, 'group', {'role': 'sys', 't': now_str(), 'text': '⚠️ 处理出错：%s' % str(e)[:200]})
            self._finish()

    def _private_worker(self, mid, text):
        try:
            m = self.member_map[mid]
            cfg = self._cfg(mid)
            if not is_configured(cfg):
                self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '⚠️ 我还没接入模型，请在「模型设置」里为我配置 API Key / 本地 Ollama 后再聊。'})
                self._finish()
                return
            msgs = [{'role': 'system', 'content': m['persona'] + '\n现在是用户和你的私聊框，只有你们两个人。'}]
            for msg in self._thread(mid)[-14:]:
                r = msg.get('role')
                if r == 'user':
                    msgs.append({'role': 'user', 'content': msg.get('text', '')})
                elif r == 'member':
                    msgs.append({'role': 'assistant', 'content': msg.get('text', '')})
            ok, out = call_model(cfg, msgs, timeout=150)
            if ok:
                self.after(0, self._ui_append, mid, {'role': 'member', 'id': mid, 't': now_str(), 'text': out})
            else:
                self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '⚠️ 调用失败：%s' % out})
            self._finish()
        except Exception as e:
            log('private_worker error: %r' % e)
            self.after(0, self._ui_append, mid, {'role': 'sys', 't': now_str(), 'text': '⚠️ 处理出错：%s' % str(e)[:200]})
            self._finish()

    def _clear_current(self):
        if not messagebox.askyesno('清空', '清空当前聊天框的全部记录？（不可恢复）'):
            return
        if self.current == 'group':
            self.chats['group'] = []
        else:
            self.chats['private'][self.current] = []
        self._save_chats()
        self.chat.render()

    def _open_settings(self):
        SettingsDialog(self)


def main():
    app = GroupChatApp()
    app.withdraw()
    splash = Splash(app)

    def _build():
        try:
            app._build_all()
        finally:
            splash.ready = True

    app.after(120, _build)
    app.mainloop()


if __name__ == '__main__':
    main()