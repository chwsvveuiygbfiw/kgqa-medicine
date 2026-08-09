# encoding=utf-8

"""
@desc:main函数，整合整个处理流程。
"""
from KGQA_Based_On_medicine.settings import fuseki,q2s
from kgqa import knowledge_engine

def query_function(question):
    try:
        question = (question or '').strip()
        if not question:
            return '请输入一个问题。'

        my_query = q2s.get_sparql(question.encode('utf-8'))
        if my_query is None:
            local_answer = knowledge_engine.fallback_answer(question)
            if local_answer:
                if knowledge_engine.needs_general_answer(question):
                    llm_answer = knowledge_engine.llm_answer(question, '')
                else:
                    llm_answer = knowledge_engine.llm_answer(question, local_answer)
                if llm_answer:
                    return llm_answer
                return local_answer
            llm_answer = knowledge_engine.llm_answer(question, '')
            if llm_answer:
                return llm_answer
            return '我暂时无法理解这个问题，可以换个问法试试。'

        result = fuseki.get_sparql_result(my_query)
        value = fuseki.get_sparql_result_value(result)

        if isinstance(value, bool):
            return '是的' if value else '知识库中暂时没有找到相关答案。'

        if len(value) == 0:
            return '知识库中暂时没有这个问题的答案。'
        if len(value) == 1:
            return value[0]
        return u'、'.join(value)
    except Exception as exc:
        return '查询服务暂时不可用，请确认 Fuseki 服务已经启动。详细信息：%s' % exc

if __name__ == '__main__':
    while True:
        question = input('请输入你的问题：')
        #print(question.encode('utf-8'))
        #isinstance(question.encode('utf-8'))
        my_query = q2s.get_sparql(question.encode('utf-8'))
        #print(my_query)
        if my_query is not None:
            result = fuseki.get_sparql_result(my_query)
            value = fuseki.get_sparql_result_value(result)

            # TODO 判断结果是否是布尔值，是布尔值则提问类型是"ASK"，回答“是”或者“不知道”。
            if isinstance(value, bool):
                if value is True:
                    print('Yes')
                else:
                    print('I don\'t know. :(')
            else:
                # TODO 查询结果为空，根据OWA，回答“不知道”
                if len(value) == 0:
                    print('I don\'t know. :(')
                elif len(value) == 1:
                    print(len(value[0]))
                    print(value[0])
                else:
                    output = ''
                    for v in value:
                        output += v + u'、'
                    print(output)

        else:
            # TODO 自然语言问题无法匹配到已有的正则模板上，回答“无法理解”
            print('I can\'t understand. :(')

        print('#' * 100)

