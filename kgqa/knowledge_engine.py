# encoding=utf-8

import json
import urllib.request

import jieba

from kgqa import graph_service


TYPE_LABELS = {
    'disease': '疾病',
    'drug': '药品',
    'symptom': '症状',
}

PROP_LABELS = {
    'jibingname': '疾病名称',
    'proname': '药品名称',
    'zzname': '症状名称',
    'haszhengzhuang': '相关症状',
    'relatedisease': '相关疾病',
    'needcure': '相关药品',
    'cure': '可治疗疾病',
    'bingfazheng': '并发症',
    'bingyin': '病因',
    'gaishu': '概述',
    'zhiliao': '治疗',
    'yufang': '预防',
    'gazhzh': '功效',
    'pzwh': '批准文号',
    'zzgaishu': '症状概述',
    'zzbingyin': '症状病因',
    'zzyufang': '症状预防',
}

# 口语说法到知识库用词的简单映射，可按需扩充
SYNONYMS = {
    '牙疼': ['牙痛', '牙龈肿痛'],
    '头疼': ['头痛'],
    '胃疼': ['胃痛'],
    '肚子疼': ['腹痛'],
    '发烧': ['发热'],
}

STOPWORDS = {
    '什么', '怎么', '如何', '注意', '需要', '最近', '一直', '回事',
    '可以', '一下', '我', '你', '他', '这', '那', '吗', '呢', '的',
    '了', '是', '要', '会', '有', '没', '很', '多',
}

ADVICE_WORDS = (
    '怎么办', '怎么治', '怎么处理', '如何处理', '怎么缓解', '如何缓解',
    '止痛', '看什么科', '吃什么药', '用什么药', '怎么止痛',
)

GENERAL_QUESTION_WORDS = (
    '搭配', '一起吃', '相互作用', '禁忌', '能不能同时',
    '能不能一起吃', '副作用', '可以同时吃', '同服',
)


def _short_predicate(predicate):
    return predicate.rsplit('#', 1)[-1]


def _extract_keywords(question):
    words = [w.strip() for w in jieba.cut(question)
             if len(w.strip()) >= 2 and w.strip() not in STOPWORDS]
    seen = set()
    result = list()
    for word in words:
        if word not in seen:
            seen.add(word)
            result.append(word)
    return result


def _expand_keywords(keywords):
    expanded = list()
    seen = set()
    for keyword in keywords:
        for candidate in [keyword] + SYNONYMS.get(keyword, []):
            if candidate not in seen:
                seen.add(candidate)
                expanded.append(candidate)
    return expanded


def _search_candidates(question):
    keywords = _extract_keywords(question)
    expanded = _expand_keywords(keywords)
    for oral, aliases in SYNONYMS.items():
        if oral in question:
            expanded.extend(aliases)
    candidates = list()
    seen = set()
    for keyword in list(dict.fromkeys(expanded)) + [question]:
        for item in graph_service.search_entities(keyword, limit=6):
            name = item['name']
            if name not in seen:
                seen.add(name)
                candidates.append(item)
        if len(candidates) >= 10:
            break
    priority = {'disease': 0, 'symptom': 1, 'drug': 2}

    def sort_key(item):
        name = item.get('name') or ''
        exact = name in question
        prefix = any(name.startswith(keyword) for keyword in expanded if keyword)
        pain = ('疼' in question or '痛' in question) and ('疼' in name or '痛' in name)
        return (
            0 if exact else 1,
            0 if prefix else 1,
            0 if pain else 1,
            priority.get(item.get('type'), 3),
        )

    candidates.sort(key=sort_key)
    return candidates[:6]


def _entity_props(name, entity_type):
    prop = graph_service.TYPE_PROPS.get(entity_type)
    if not prop:
        return list()
    safe_name = graph_service._esc(name)
    return graph_service._query(
        graph_service.SPARQL_PREFIX +
        u"SELECT ?p ?o WHERE { ?s %s '%s' . ?s ?p ?o }" % (prop, safe_name)
    )


def _diseases_of_symptom(name):
    rows = graph_service._query(
        graph_service.SPARQL_PREFIX +
        u"SELECT ?d WHERE { ?s :zzname '%s' . ?s :relatedisease ?d } LIMIT 10" %
        graph_service._esc(name)
    )
    uris = [row.get('d') for row in rows if row.get('d')]
    names = graph_service._resolve_names(uris)
    return [names.get(uri, uri) for uri in uris]


def summarize_entity(name, entity_type, advice_mode=False):
    rows = _entity_props(name, entity_type)
    props = dict()
    uri_values = list()
    for row in rows:
        predicate = row.get('p')
        obj = row.get('o')
        if not predicate or not obj:
            continue
        label = PROP_LABELS.get(_short_predicate(predicate), _short_predicate(predicate))
        row_types = row.get('__types__', {})
        if row_types.get('o') == 'uri' or obj.startswith(('http://', 'file://')):
            uri_values.append(obj)
            props.setdefault(label, list()).append(obj)
        else:
            props.setdefault(label, list()).append(obj)
    if uri_values:
        names = graph_service._resolve_names(uri_values)
        for label, values in props.items():
            props[label] = [names.get(value, value) for value in values]

    lines = [u'【%s】%s' % (TYPE_LABELS.get(entity_type, entity_type), name)]
    if advice_mode:
        order = ['治疗', '预防', '相关药品', '症状预防', '症状概述', '症状病因',
                 '概述', '病因']
    else:
        order = ['症状概述', '症状病因', '症状预防', '概述', '病因', '相关症状',
                 '相关疾病', '相关药品', '可治疗疾病', '治疗', '预防', '并发症',
                 '功效', '批准文号']
    added = 0
    for label in order:
        if label not in props:
            continue
        values = list(dict.fromkeys(value for value in props[label] if value))
        if not values:
            continue
        text = u'；'.join(values)
        if len(text) > 160:
            text = text[:160] + '...'
        lines.append(u'%s：%s' % (label, text))
        added += 1
        if added >= 3:
            break
    return '\n'.join(lines)


def fallback_answer(question):
    candidates = _search_candidates(question)
    if not candidates:
        return None

    advice_mode = any(word in question for word in ADVICE_WORDS)
    main = candidates[0]
    type_label = TYPE_LABELS.get(main.get('type'), '条目')
    parts = [u'根据知识图谱，你的问题最可能与“%s”这个%s相关。' % (main['name'], type_label)]

    summary = summarize_entity(main['name'], main['type'], advice_mode=advice_mode)
    if summary:
        parts.append(summary)

    if main.get('type') == 'symptom':
        for disease_name in _diseases_of_symptom(main['name'])[:2]:
            text = summarize_entity(disease_name, 'disease', advice_mode=advice_mode)
            if text:
                parts.append(text)

    others = list()
    for item in candidates[1:4]:
        if item['name'] != main['name']:
            others.append(u'%s（%s）' % (
                item['name'],
                TYPE_LABELS.get(item.get('type'), '条目'),
            ))
    if others:
        parts.append(u'知识图谱中还有其他相关条目：%s。你可以继续追问具体某一条。' % '、'.join(others[:3]))

    return '\n\n'.join(parts)


def needs_general_answer(question):
    return any(word in question for word in GENERAL_QUESTION_WORDS)


def llm_answer(question, context=''):
    from KGQA_Based_On_medicine import settings
    config = getattr(settings, 'LLM_CONFIG', {})
    api_key = config.get('api_key') or ''
    if not config.get('enabled') or not api_key:
        return None

    url = config.get('base_url', '').rstrip('/') + '/chat/completions'
    system = (
        '你是一个医药知识问答助手。请优先根据提供的知识图谱资料回答用户问题，'
        '知识图谱资料可能包含与问题相关或无关的条目，请只采用与问题直接相关的部分，'
        '资料无关时直接依据医学常识回答。资料不足时可以补充常见医学常识，'
        '但不要给出具体处方或剂量。'
        '回答要简洁自然，使用简体中文，并提醒用户症状严重时应及时就医。'
    )
    messages = [{'role': 'system', 'content': system}]
    if context:
        messages.append({
            'role': 'user',
            'content': '知识图谱资料：\n' + context + '\n\n用户问题：' + question,
        })
    else:
        messages.append({'role': 'user', 'content': '用户问题：' + question})

    payload = {
        'model': config.get('model'),
        'messages': messages,
        'temperature': 0.4,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + api_key,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            data = json.loads(response.read().decode('utf-8'))
        return data['choices'][0]['message']['content'].strip()
    except Exception:
        return None
