"""Shared data checks. No page content or fixed page templates live here."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {'basics': ('基础用法','Basics'), 'more': ('更多用法','More uses'),
              'talk': ('生活对话','Daily talk'), 'practice': ('趣味练习','Practice'),
              'review': ('重点回顾','Review'), 'answers': ('参考答案','Answers')}
ROLES = {'title','story','rule','example','teacher','support','chat','question','answers','caption','diagram','art'}
DEFAULT_SIZES = {'title':(34,27),'story':(24,21),'rule':(22,20),'example':(27,21),
                 'teacher':(22,20),'support':(19,18),'chat':(23,20),'question':(23,20),
                 'answers':(17,16),'caption':(19,18)}

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write(path, value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def topic(number):
    return next(t for t in read(ROOT/'references/topics.json')['topics'] if int(t['id']) == int(number))

def content(node):
    return ' '.join(str(node.get(k,'')) for k in ('en','cn','text','formula'))

def asset_path(project, asset):
    value=asset.get('path','')
    if value.startswith('skill:'):
        return ROOT/value[6:]
    return project/value

def box(value):
    return isinstance(value,list) and len(value)==4 and all(isinstance(x,(int,float)) for x in value) and value[2]>0 and value[3]>0
