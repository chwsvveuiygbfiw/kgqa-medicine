# encoding=utf-8

"""
@desc: 将自然语言转为SPARQL查询语句
"""

from kgqa.KB_query import question_drug_template
from kgqa.KB_query import word_tagging


class Question2Sparql:
    def __init__(self, dict_paths):
        self.tw = word_tagging.Tagger(dict_paths)
        self.rules = question_drug_template.rules

    def get_sparql(self, question):
        """
        进行语义解析，找到匹配的模板，返回对应的SPARQL查询语句
        :param question:
        :return:
        """
        word_objects = self.tw.get_word_objects(question)
        queries = list()

        for rule in self.rules:
            # word_objects是一个列表，元素为是包含词语和词语对应词性的对象
            query, num = rule.apply(word_objects)

            if query is not None:
                queries.append((num, query))

        if len(queries) == 0:
            return None
        else:
            # 匹配到多个模板时，按规则定义顺序返回第一个匹配结果
            queries.sort(key=lambda item: item[0])
            return queries[0][1]

if __name__ == '__main__':
    q2s = Question2Sparql(['./external_dict/jibing_pos_name.txt', './external_dict/drug_pos_name.txt','./external_dict/symptom_pos.txt'])
    #question = '喉插管损伤有什么症状？'
    #question = '马来酸罗格列酮片的批准文号是什么?'
    #question = '怎么预防不完全性肠梗阻?'
    question = '我出现喉痒咳嗽，应该得了什么病？'
    my_query = q2s.get_sparql(question.encode('utf-8'))
    print(my_query)
