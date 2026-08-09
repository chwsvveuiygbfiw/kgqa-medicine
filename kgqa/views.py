import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from kgqa import graph_service
from kgqa.KB_query import query_main


def search_post(request):
    ctx = {}
    if request.method == 'POST':
        question = request.POST.get('q', '').strip()
        if question:
            ctx['question'] = question
            ctx['rlt'] = query_main.query_function(question)
    return render(request, 'post.html', ctx)


def graph_page(request):
    return render(request, 'graph.html')


@csrf_exempt
def api_answer(request):
    question = ''
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8') or '{}')
            question = payload.get('question') or ''
        except Exception:
            question = request.POST.get('q') or ''
    else:
        question = request.GET.get('question') or ''
    print('QUESTION:', question.encode('unicode_escape').decode('ascii'), flush=True)
    return JsonResponse({
        'question': question,
        'answer': query_main.query_function(question),
    })


@csrf_exempt
def api_graph(request):
    name = (request.GET.get('name') or '').strip()
    type_hint = (request.GET.get('type') or '').strip() or None
    if not name:
        return JsonResponse({'error': '请输入疾病、药品或症状名称'}, status=400)
    data = graph_service.get_graph(name, type_hint)
    if data is None:
        suggestions = graph_service.search_entities(name, type_hint)
        return JsonResponse({
            'error': '知识库中没有找到“%s”，可以试试下面的相似名称。' % name,
            'suggestions': suggestions,
        }, status=404)
    return JsonResponse(data)
