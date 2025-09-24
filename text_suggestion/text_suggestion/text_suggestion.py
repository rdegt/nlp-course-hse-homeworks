import json
import re
import reflex as rx
from models import WordCompletor, NGramLanguageModel, TextSuggestion
from models import get_tokens


try:
    with open("corpus.json", "r", encoding="utf-8") as f:
        CORPUS: list[list[str]] = json.load(f)

except Exception:
    CORPUS = [
        ["hello", "team", "let", "us", "meet", "tomorrow"],
    ]


MIN_COUNT = 5
N_GRAMM = 2
TOP_K_WORD = 3
PHRASE_LEN = 3
N_TEXTS = 3
N_CORPUS = 300000

WORD_COMPLETOR = WordCompletor(CORPUS[:N_CORPUS], min_count=MIN_COUNT)
NGRAM_MODEL = NGramLanguageModel(CORPUS[:N_CORPUS], n=N_GRAMM)
TEXT_SUGGESTION_MODEL = TextSuggestion(WORD_COMPLETOR, NGRAM_MODEL)
print("Модели инициализированы")


def to_tokenize_str(s: str) -> list[str]:
    return get_tokens(s)

def split_sentence(text: str) -> tuple[list[str], str]:
    match = re.search(r"([a-zA-Z0-9']*)$", text)
    last_word = ""
    if match:
        last_word = match.group(1).lower()
    needed_index = len(text) - len(last_word)
    words_before = text[:needed_index]
    tokens_before = to_tokenize_str(words_before)
    return tokens_before, last_word


class State(rx.State):
    query: str = ""
    word_prefix: str = "" # текущий недописанный префикс
    word_alternatives: list[str] = []
    word_inline_suggestion: str = "" # часть лучшего слова с нажатием энтера/таба
    phrases_alternatives: list[list[str]] = []
    phrase_inline: str = "" # подсказка фразы с нажатием энтера/таб

    def on_change(self, value: str):
        self.query = value
        _, current_prefix = split_sentence(value)
        self.word_prefix = current_prefix
        # в первую очередь если есть недописанный префикс - обрабатываем его
        if current_prefix:
            words, _ = WORD_COMPLETOR.get_words_and_probs(current_prefix)
            if words:
                top_words = words[:TOP_K_WORD]
                self.word_alternatives = list(top_words) # без list кстати не работало почему-то
                best_word = top_words[0]
                if len(best_word) > 0:
                    self.word_inline_suggestion = best_word[len(current_prefix):] 
                else:
                    self.word_inline_suggestion = ""
            else:
                self.word_alternatives = []
                self.word_inline_suggestion = ""
                self.phrases_alternatives = []
        else:
            self.word_alternatives = []
            self.word_inline_suggestion = ""
            self.word_alternatives = []
        
        # теперь для подсказки фраз
        if not current_prefix:
            tokens_from_text = to_tokenize_str(value)
            # print("our tokens", tokens_from_text)
            suggested_phrases = TEXT_SUGGESTION_MODEL.suggest_text(tokens_from_text, PHRASE_LEN, N_TEXTS)

            # дополняем inline жадным сообщением, а остальные сохраняем
            print(type(suggested_phrases))
            if len(suggested_phrases) > 0:
                self.phrase_inline = " " + " ".join(suggested_phrases[0])
            else:
                 self.phrase_inline = ""

            if len(suggested_phrases) > 1:
                # это для списка альтернативных фраз
                self.phrases_alternatives = suggested_phrases[1:]
        else:
            self.phrase_inline = ""

    def replace_current_word(self, word: str):
        if not self.word_prefix:
            return
        needed_index = len(self.query) - len(self.word_prefix)
        self.query = self.query[:needed_index] + word
        self.on_change(self.query)

    def replace_current_phrase(self, words: list[str]):
        if not self.query:
            return
        print('hello, world')
        self.query = self.query + " ".join(words)
        # здесь words это чисто продолжение запроса, обрезку сделали в модели
        self.on_change(self.query)

    def accept_suggestion_inline(self):
        if self.word_prefix and self.word_inline_suggestion:
            self.query += self.word_inline_suggestion + " "
            self.on_change(self.query)
        elif (not self.word_prefix) and (self.phrase_inline):
            self.query += self.phrase_inline + " "
            self.on_change(self.query)

    def to_send(self, key: str = ""):
        k = (key or "").lower()
        if k in ("enter", "tab"):
            self.accept_suggestion_inline()


def word_suggestions_bar():
    return rx.cond(
        State.word_alternatives,
        rx.hstack(
            rx.foreach(
                State.word_alternatives,
                lambda w: rx.badge(
                    w,
                    on_click=lambda *_: State.replace_current_word(w),
                    cursor="pointer",
                    variant="surface",
                    size="2",
                ),
            ),
            spacing="2",
            align="center",
            justify="center",
            width="100%",
        ),
        rx.box(),
    )

def phrases_suggestions_bar():
    def render_btn(seq):
        return rx.box(
            rx.hstack(
                rx.foreach(
                    seq,
                    lambda tok: rx.badge(tok, variant="soft", size="1"),
                ),
                spacing="1", # 2 уже слишком много было
            ),
            on_click=lambda *_: State.replace_current_phrase(seq),
            cursor="pointer",
            padding="5px 5px",
            border_radius="5px",
            border=f"1px solid {rx.color('gray', 5)}",
            _hover={"background": rx.color("gray", 3)},
        )

    return rx.cond(
        State.phrases_alternatives,
        rx.hstack(
            rx.foreach(
                State.phrases_alternatives,
                render_btn,
            ),
            spacing="2",
            align="center",
            justify="center",
            width="100%",
        ),
        rx.box(),
    )

def main_bar():
    suggestion_inline = rx.cond(
        State.word_prefix, # по сути как if
        State.word_inline_suggestion, # сначала, если есть, показываем автодоп слова
        State.phrase_inline, # а затем фразу
    )

    return rx.hstack(
        rx.input(
            value=State.query,
            placeholder="Наберите текст",
            on_change=State.on_change,
            on_key_down=State.to_send, # для энтера/таба
            width="650px",
            size="3",
            font_family="monospace",
        ),
        rx.text(
            suggestion_inline,
            color=rx.color("gray", 10),
            font_family="monospace",
            size="3",
            min_width="0px",
            overflow="hidden",
            white_space="nowrap",
        ),
        align="center",
    )

def index() -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.heading("Автодополнение", size="5"),
            word_suggestions_bar(),
            main_bar(),
            phrases_suggestions_bar(),
            spacing="3",
            width="750px",
            align="center",
        ),
        padding="50px",
        height="100vh",
    )


app = rx.App()
app.add_page(index, route="/", title="Автодополнение")
