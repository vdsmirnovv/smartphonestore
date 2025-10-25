
import json, pickle
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

INTENTS_PATH = Path("data/intents.json")
VECT_PATH = Path("models/vectorizer.pkl")
MODEL_PATH = Path("models/intent_model.pkl")

def load_dataset():
    data = json.loads(INTENTS_PATH.read_text(encoding="utf-8"))
    texts, labels = [], []
    for intent in data["intents"]:
        tag = intent["tag"]
        for p in intent["patterns"]:
            if p is None: 
                continue
            txt = str(p).strip().lower()
            if txt:
                texts.append(txt)
                labels.append(tag)
    return texts, labels

def main():
    texts, labels = load_dataset()
    vectorizer = TfidfVectorizer(ngram_range=(1,2), min_df=1)
    X = vectorizer.fit_transform(texts)
    clf = LogisticRegression(max_iter=300)
    clf.fit(X, labels)

    VECT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(VECT_PATH, "wb") as f: pickle.dump(vectorizer, f)
    with open(MODEL_PATH, "wb") as f: pickle.dump(clf, f)
    print("OK: model & vectorizer saved. Classes:", sorted(set(labels)))

if __name__ == "__main__":
    main()
