import pandas as pd
import json
from models import to_clean, get_tokens

emails = pd.read_csv("emails.csv")
emails["message"] = emails["message"].apply(to_clean)

corpus = [get_tokens(text) for text in emails["message"]]

with open("corpus.json", "w", encoding="utf-8") as f:
    json.dump(corpus, f, ensure_ascii=False)
    
print("corpus.json")
