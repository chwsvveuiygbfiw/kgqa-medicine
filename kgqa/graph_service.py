# encoding=utf-8

from collections import OrderedDict

from SPARQLWrapper import SPARQLWrapper, JSON


ENDPOINT_URL = 'http://localhost:3030/kgdrug/query'

SPARQL_PREFIX = u"""
PREFIX : <http://www.kgdrug.com#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

TYPE_PROPS = {
    'disease': ':jibingname',
    'drug': ':proname',
    'symptom': ':zzname',
}

PROP_LABELS = {
    ':jibingname': '疾病名称',
    ':proname': '药品名称',
    ':zzname': '症状名称',
    ':haszhengzhuang': '症状',
    ':relatedisease': '相关疾病',
    ':needcure': '用药',
    ':cure': '可治疗',
    ':bingfazheng': '并发症',
    ':bingyin': '病因',
    ':gaishu': '概述',
    ':zhiliao': '治疗',
    ':yufang': '预防',
    ':gazhzh': '功效',
    ':pzwh': '批准文号',
    ':zzgaishu': '症状概述',
    ':zzbingyin': '症状病因',
    ':zzyufang': '症状预防',
    'rdf:type': '类型',
}


def _esc(value):
    return str(value).replace('\\', '\\\\').replace("'", "\\'")


def _query(sparql):
    conn = SPARQLWrapper(ENDPOINT_URL)
    conn.setQuery(sparql)
    conn.setReturnFormat(JSON)
    result = conn.query().convert()

    if 'boolean' in result:
        return result['boolean']

    head = result.get('head', {}).get('vars', [])
    rows = list()
    for binding in result.get('results', {}).get('bindings', []):
        row = OrderedDict()
        types = dict()
        for h in head:
            if h in binding and binding[h].get('value'):
                row[h] = binding[h]['value']
                types[h] = binding[h].get('type')
        row['__types__'] = types
        rows.append(row)
    return rows


def _prop_label(predicate):
    short = predicate.rsplit('#', 1)[-1]
    if short in ('type',):
        return '类型'
    if predicate.startswith('http://www.kgdrug.com#'):
        short = predicate[len('http://www.kgdrug.com#'):]
        return PROP_LABELS.get(':' + short, short)
    return short


def _entity_type(predicate):
    value = predicate.rsplit('/', 1)[-1].rsplit('#', 1)[-1]
    if value == 'disease':
        return '疾病'
    if value == 'drug':
        return '药品'
    if value == 'symptom':
        return '症状'
    return '实体'


def _find_entity(name, type_hint=None):
    safe_name = _esc(name)
    for entity_type, prop in TYPE_PROPS.items():
        if type_hint and entity_type != type_hint:
            continue
        rows = _query(SPARQL_PREFIX +
                      u"SELECT ?s WHERE { ?s %s '%s' } LIMIT 1" % (prop, safe_name))
        if rows and rows[0].get('s'):
            return rows[0]['s'], entity_type
    return None, None


def _resolve_names(uris):
    if not uris:
        return dict()
    values = ' '.join('<' + _esc(u) + '>' for u in uris)
    rows = _query(SPARQL_PREFIX +
                  u"SELECT ?s ?n WHERE { VALUES ?s { %s } "
                  u"{ ?s :jibingname ?n } UNION { ?s :proname ?n } "
                  u"UNION { ?s :zzname ?n } }" % values)
    names = dict()
    for row in rows:
        subj = row.get('s')
        name = row.get('n')
        if subj and name and subj not in names:
            names[subj] = name
    return names


def search_entities(keyword, type_hint=None, limit=8):
    safe_keyword = _esc(keyword)
    candidates = list()
    seen = set()
    for entity_type, prop in TYPE_PROPS.items():
        if type_hint and entity_type != type_hint:
            continue
        rows = _query(SPARQL_PREFIX +
                      u"SELECT DISTINCT ?n WHERE { ?s %s ?n . "
                      u"FILTER(CONTAINS(?n, '%s')) } LIMIT %d" % (prop, safe_keyword, limit))
        for row in rows:
            name = row.get('n')
            if name and name not in seen:
                seen.add(name)
                candidates.append({'name': name, 'type': entity_type})
        if len(candidates) >= limit:
            break
    return candidates[:limit]


def get_graph(name, type_hint=None):
    uri, entity_type = _find_entity(name, type_hint)
    if not uri:
        return None

    safe_uri = _esc(uri)
    nodes = OrderedDict()
    nodes[uri] = {
        'id': uri,
        'name': name,
        'category': entity_type,
        'details': list(),
    }
    links = list()
    pending_names = dict()
    property_count = 0

    outbound = _query(SPARQL_PREFIX +
                      u"SELECT ?p ?o WHERE { <%s> ?p ?o } LIMIT 80" % safe_uri)
    for row in outbound:
        predicate = row.get('p')
        obj = row.get('o')
        if not predicate or not obj:
            continue
        label = _prop_label(predicate)
        row_types = row.get('__types__', {})
        if row_types.get('o') == 'uri' or obj.startswith(('http://', 'file://')):
            if obj not in nodes:
                nodes[obj] = {
                    'id': obj,
                    'name': obj.rsplit('/', 1)[-1].rsplit('#', 1)[-1],
                    'category': 'entity',
                    'details': list(),
                }
                pending_names[obj] = label
            links.append({'source': uri, 'target': obj, 'label': label})
        else:
            short_value = obj if len(obj) <= 40 else obj[:40] + '...'
            node_id = 'attr:%s:%s' % (predicate, obj[:40])
            if node_id in nodes:
                links.append({'source': uri, 'target': node_id, 'label': label})
                continue
            if property_count < 24:
                property_count += 1
                nodes[node_id] = {
                    'id': node_id,
                    'name': short_value,
                    'category': 'property',
                    'details': [obj],
                }
                links.append({'source': uri, 'target': node_id, 'label': label})
            nodes[uri]['details'].append('%s：%s' % (label, short_value))

    inbound = _query(SPARQL_PREFIX +
                     u"SELECT ?s ?p WHERE { ?s ?p <%s> } LIMIT 120" % safe_uri)
    for row in inbound:
        subj = row.get('s')
        predicate = row.get('p')
        if not subj or not predicate:
            continue
        if subj not in nodes:
            nodes[subj] = {
                'id': subj,
                'name': subj.rsplit('/', 1)[-1].rsplit('#', 1)[-1],
                'category': 'entity',
                'details': list(),
            }
            pending_names[subj] = _prop_label(predicate)
        links.append({'source': subj, 'target': uri, 'label': _prop_label(predicate)})

    names = _resolve_names([node_id for node_id in pending_names
                            if node_id.startswith(('http://', 'file://'))])
    for node_id, relation in pending_names.items():
        if node_id in names:
            nodes[node_id]['name'] = names[node_id]
        if relation:
            nodes[node_id]['details'].append(relation)

    return {
        'center': name,
        'nodes': list(nodes.values()),
        'links': links,
    }
