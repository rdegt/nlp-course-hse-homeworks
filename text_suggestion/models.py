import re
import nltk
nltk.download('punkt')
nltk.download('punkt_tab')
import pandas as pd
from nltk.tokenize import RegexpTokenizer
from typing import List, Union
import math


URL_HTTTP   = re.compile(r"(https?://\S+)", re.IGNORECASE)
URL_WWW = re.compile(r"(www\.\S+)", re.IGNORECASE)
EMAIL  = re.compile(r"\b[a-z0-9._+-=]+@[a-z0-9.-]+\.[a-z]{2,}\b", re.IGNORECASE)
LINES = re.compile(r"-{3,}")
NAMES = re.compile(r"\b[a-z0-9._%+-]+@(?:enron|ect|ees)\b", re.IGNORECASE)
NAMES_EXTRA = re.compile(r"\b[ A-Za-z.'-]+/[A-Z]{2,5}/")
WORD = r"[^\W\d_]+(?:[-'][^\W\d_]+)*"
PUNCT = r"[^\w\s]"
TOKEN_PATTERN = rf"(?:{WORD})"


def extra_clean(s):
    s = URL_HTTTP.sub(" ", s)
    s = URL_WWW.sub(" ", s)
    s = EMAIL.sub(" ", s)
    s = LINES.sub(" ", s)
    s = NAMES.sub(" ", s)
    s = NAMES_EXTRA.sub(" ", s)
    s.strip()
    return s


def to_clean(s):
    new_string = re.split(r"\n\n", s, maxsplit=1)[-1]
    pattern = r"-{5,}\s*Forwarded by.*?(?:-{5,}|$)"
    first_block = re.search(pattern, new_string, flags=re.IGNORECASE | re.DOTALL)
    first_text = new_string
    second_block = ""
    if first_block:
      first_text = new_string[:first_block.start()].strip()
      second_block = new_string[first_block.start():].strip()

    return extra_clean(extract_texts(first_text).strip() + extract_texts(second_block).strip())

def extract_texts(s):
  lines = s.splitlines()
  messages = []
  for line in lines:
    # фильтры
    if re.match(r"^\s*-{3,}.*Forwarded by", line):
      continue
    if re.match(r"^\s*-{5,}\s*$", line):
      continue
    if re.match(r"^\s*(To|cc|Subject)\s*:", line ):
      continue
    if re.match( r"^\s*\d{1,2}/\d{1,2}/\d{4}\b", line):
      continue
    messages.append(line.strip())
  result = ' '.join(messages)
  return result


tokenizer = RegexpTokenizer(TOKEN_PATTERN)

def get_tokens(text):
    text = text.lower()
    tokens = tokenizer.tokenize(text)
    return tokens



class PrefixTreeNode:
    def __init__(self):
        self.children: dict[str, PrefixTreeNode] = {}
        self.is_end_of_word = False

class PrefixTree:
    def __init__(self, vocabulary: List[str]):
        """
        vocabulary: список всех уникальных токенов в корпусе
        """
        self.root = PrefixTreeNode()
        # your code here

        for token in vocabulary:
            current_node = self.root
            size_token = len(token)
            for i in range(size_token):
              c = token[i]
              if c in current_node.children:
                current_node = current_node.children[c]
              else:
                current_node.children[c] = PrefixTreeNode()
                current_node = current_node.children[c]
              if i == size_token - 1:
                current_node.is_end_of_word = True



    def search_prefix(self, prefix) -> List[str]:
        """
        Возвращает все слова, начинающиеся на prefix
        prefix: str – префикс слова
        """

        current_node = self.root
        result = []

        def dfs(node, current_word):
            if node.is_end_of_word:
                result.append(current_word)
            for symbol in node.children.keys():
                dfs(node.children[symbol], current_word + symbol)
            return
        # пройтись по самому префиксу
        # если префикса нет в дереве, над что-то вернуть []
        for i in range(len(prefix)):
            c = prefix[i]
            if c in current_node.children:
                current_node = current_node.children[c]
            else:
                return []

        if current_node.is_end_of_word:
            result.append(prefix)

        for symbol, node in current_node.children.items():
            dfs(node, prefix + symbol)
        return result


class WordCompletor:
    def __init__(self, corpus, min_count=1):
        """
        corpus: list – корпус текстов
        """
        # your code here
        vocabulary = {}
        for text in corpus:
            for word in text:
                vocabulary[word] = vocabulary.get(word, 0) + 1


        self.vocabulary = [word for word, count in vocabulary.items() if count >= min_count]
        frequences = {word: count for word, count in vocabulary.items() if count >= min_count}

        sum_vocab = sum(frequences.values())
        self.prob = {word: count / sum_vocab for word, count in frequences.items()}

        self.prefix_tree = PrefixTree(self.vocabulary)


    def get_words_and_probs(self, prefix: str) -> (List[str], List[float]):
        """
        Возвращает список слов, начинающихся на prefix,
        с их вероятностями (нормировать ничего не нужно)
        """
        words = self.prefix_tree.search_prefix(prefix)
        if words == [''] or not words:
            return [], []
        result = [(word, self.prob[word]) for word in words if word in self.prob]
        result.sort(key=lambda x: (-x[1],x[0])) # сортируем по вероят и лексикограф
        words, probs = zip(*result)
        return words, probs
    



class NGramLanguageModel:
    def __init__(self, corpus, n=3):

        self.n = n
        self.frequences = {}
        self.total = {}

        for text in corpus:
          for i in range(len(text) - self.n):
            gram = tuple(text[i:i+self.n])
            next_word = text[i+self.n]
            if gram in self.frequences:
              self.total[gram] += 1
              self.frequences[gram][next_word] = self.frequences[gram].get(next_word, 0) + 1
            else:
              self.total[gram] = 1
              self.frequences[gram] = {next_word: 1}


    def get_next_words_and_probs(self, prefix: list) -> (List[str], List[float]):
        """
        Возвращает список слов, которые могут идти после prefix,
        а так же список вероятностей этих слов
        """

        next_words, probs = [], []

        prefix_tuple = tuple(prefix[-self.n:])
        if prefix_tuple not in self.frequences:
          return next_words, probs
        total_sum = self.total[prefix_tuple]

        words_and_probs = list(self.frequences[prefix_tuple].items())
        words_and_probs.sort(key=lambda x: (-x[1],x[0])) # сортируем по вероят и лексикограф
        next_words = [word for word, _ in words_and_probs]
        probs = [count / total_sum for _, count in words_and_probs]

        return next_words, probs
    



class TextSuggestion:
    def __init__(self, word_completor, n_gram_model):
        self.word_completor = word_completor
        self.n_gram_model = n_gram_model


    def greedy_search(self, text: Union[str, list], n_words=3):

        if isinstance(text, str):
            text = get_tokens(text)

        # в отличие от модели в ноутбуке, здесь prefix считается уже дописанным
  
        current_text = list(text)
        for _ in range(n_words):
            next_words, _ = self.n_gram_model.get_next_words_and_probs(current_text)
            if len(next_words) != 0:
              next_word = next_words[0]
              current_text.append(next_word)
            else:
              break
        return current_text

    def beam_search(self, text:Union[str, list], n_words=3, beam_size=2):
        eps = 1e-10
        if isinstance(text, str):
            text = get_tokens(text)
        # считаем, что префикс уже полностью дописан
        text = list(text)
        beams = [{
            "context": text, 
            "prob": 0.0
        }]
        for _ in range(n_words):
            # для каждого префикса получаем по beam_size слов
            # получаем по beam_size слов
            current_candidates = []
            for item in beams:
                context = item['context']
                next_words, probs = self.n_gram_model.get_next_words_and_probs(context)
                next_words = next_words[:beam_size]
                probs = probs[:beam_size]
                if len(next_words) == 0:
                    current_candidates.append(item)
                    
                for j in range(len(next_words)):
                    current_candidates.append({
                        "context": context + [next_words[j]],
                        "prob": item['prob'] + math.log(max(probs[j], eps))
                    })
            if current_candidates:
                current_candidates.sort(key=lambda x: -x["prob"])
                beams = current_candidates[:beam_size]
        return [item['context'] for item in beams]
                

    def suggest_text(self, text: Union[str, list], n_words=3, n_texts=1) -> list[list[str]]:
        """
        Возвращает возможные варианты продолжения текста (по умолчанию только один)

        text: строка или список слов – написанный пользователем текст
        n_words: число слов, которые дописывает n-граммная модель
        n_texts: число возвращаемых продолжений

        return: list[list[srt]] – список из n_texts списков слов, по n_words слов в каждом
        """
        if isinstance(text, str):
            text = get_tokens(text)

        suggestions = []
        print('our text before', text)
        suggestions.append(self.greedy_search(text, n_words))
        if n_texts > 1:
            suggestions += self.beam_search(text, n_words=n_words, beam_size=n_texts - 1)
        for i in range(0, len(suggestions)):
            suggestions[i] = suggestions[i][len(text):]
        # print('text', text)
        # print(suggestions)
        return suggestions
    
    